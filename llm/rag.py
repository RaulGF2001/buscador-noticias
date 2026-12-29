"""Respuesta generada (RAG) sobre los resultados del buscador con el LLM del IRLab.

Flujo:
    1. Elasticsearch devuelve el ranking como siempre (indice.busqueda.buscar).
    2. Se toman los N_DOCS primeros y, de cada uno, título, subtítulo y el pasaje
       que mejor encaja con la consulta (indice.busqueda.pasajes).
    3. Se envía UNA petición al LLM. La API del IRLab solo admite lotes (Batch):
       se sube un .jsonl, se crea el lote y se pregunta por su estado hasta que
       termina (unos 20 s con una petición).
    4. El LLM responde citando los artículos como [1], [2], [3].

Control del consumo (cupo de 100 000 tokens por alumno):
    - max_tokens fijo (MAX_TOKENS) y pasajes recortados (LONGITUD_PASAJE).
    - Caché en disco por (versión del prompt + consulta + ids de los documentos):
      la misma entrada no vuelve a gastar tokens. Las respuestas se guardan en
      llm/cache/ y la salida en bruto de cada lote en llm/lotes/.
    - Cada respuesta se registra en llm/tokens.csv con el acumulado y el saldo
      estimado.
    - Sin reintentos automáticos: si el servidor falla o se acaba el cupo, la
      búsqueda normal sigue funcionando y el usuario puede volver a pulsar.

El token se lee de la variable de entorno IRLAB_API_KEY (o del fichero .env
que carga Flask). Nunca va en el código.
"""

import csv
import hashlib
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

from indice.busqueda import buscar, pasajes

BASE_URL = os.environ.get("IRLAB_BASE_URL", "https://inference.irlab.org/v1")
CUPO = int(os.environ.get("IRLAB_CUPO", "100000"))

VERSION_PROMPT = "v1"   # cambiarla invalida la caché: hay que subirla al tocar el prompt
N_DOCS = 3
LONGITUD_PASAJE = 600   # caracteres por artículo
MAX_TOKENS = 300
TEMPERATURA = 0
LIMITE_ESPERA = 600     # segundos; un lote más lento se cancela y se da por fallido

CARPETA = Path(__file__).resolve().parent
CACHE = CARPETA / "cache"            # respuestas terminadas, una por clave
PENDIENTES = CARPETA / "pendientes"  # lotes en curso (no se versiona)
LOTES = CARPETA / "lotes"            # entrada y salida en bruto de cada lote
REGISTRO = CARPETA / "tokens.csv"

TERMINALES = {"completed", "failed", "cancelled", "expired"}
SIN_RESPUESTA = "Los artículos encontrados no permiten responder a esta pregunta."

SISTEMA = f"""Eres el asistente de un buscador de noticias de tecnología en español.
Respondes a la búsqueda del usuario usando SOLO la información de los artículos numerados que se te dan.
- Si la búsqueda son palabras clave, resume lo que dicen los artículos sobre ese tema.
- Responde en español, en un máximo de 120 palabras.
- Cita los artículos que uses con su número entre corchetes, por ejemplo [1] o [2][3].
- No inventes datos que no aparezcan en los artículos.
- Si los artículos no permiten responder, escribe exactamente: "{SIN_RESPUESTA}\""""

CAMPOS_REGISTRO = ["fecha", "batch_id", "clave", "consulta", "prompt_tokens",
                   "completion_tokens", "total_tokens", "finish_reason",
                   "acumulado", "saldo_estimado"]

_client = None


def disponible() -> bool:
    return bool(os.environ.get("IRLAB_API_KEY"))


def _cliente():
    global _client
    if _client is None:
        from openai import OpenAI
        # max_retries=0: sin reintentos automáticos, cada llamada fallida se ve.
        _client = OpenAI(api_key=os.environ["IRLAB_API_KEY"], base_url=BASE_URL,
                         max_retries=0, timeout=30)
    return _client


# ---------------------------------------------------------------- prompt

def contexto(consulta, sitio=None, categoria=None) -> list:
    """Los N_DOCS primeros resultados de la búsqueda, con su pasaje, numerados desde 1."""
    res = buscar(consulta, sitio=sitio, categoria=categoria, tam=N_DOCS)
    ids = [r["id"] for r in res["resultados"]]
    info = pasajes(consulta, ids, LONGITUD_PASAJE)
    return [{"n": i, "id": doc_id, **info[doc_id]}
            for i, doc_id in enumerate(ids, 1) if doc_id in info]


def mensajes(consulta, docs) -> list:
    bloques = []
    for d in docs:
        cabecera = f"[{d['n']}] {d['titulo']} ({d['sitio']}, {d['fecha'][:10]})"
        cuerpo = f"{d['subtitulo']}\n{d['pasaje']}".strip()
        bloques.append(f"{cabecera}\n{cuerpo}")
    usuario = "Artículos:\n\n" + "\n\n".join(bloques) + f"\n\nBúsqueda del usuario: {consulta}"
    return [{"role": "system", "content": SISTEMA}, {"role": "user", "content": usuario}]


def clave(consulta, docs) -> str:
    normalizada = " ".join(consulta.lower().split())
    material = json.dumps([VERSION_PROMPT, normalizada, [d["id"] for d in docs]])
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]


def peticion(cid, consulta, docs) -> dict:
    return {
        "custom_id": cid,
        "method": "POST",
        "url": "/v1/chat/completions",
        "body": {
            "messages": mensajes(consulta, docs),
            "max_tokens": MAX_TOKENS,
            "temperature": TEMPERATURA,
        },
    }


def tokens_estimados(consulta, docs) -> int:
    """Estimación previa al envío: ~3,5 caracteres por token en español, más la respuesta."""
    caracteres = sum(len(m["content"]) for m in mensajes(consulta, docs))
    return round(caracteres / 3.5) + MAX_TOKENS


# ---------------------------------------------------------------- ficheros

def _leer_json(ruta: Path):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _escribir_json(ruta: Path, datos) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporal, ruta)


def leer_cache(c: str):
    return _leer_json(CACHE / f"{c}.json")


def _registrar(fila: dict) -> None:
    acumulado = 0
    if REGISTRO.exists():
        with REGISTRO.open(encoding="utf-8", newline="") as f:
            acumulado = sum(int(r["total_tokens"] or 0) for r in csv.DictReader(f))
    acumulado += fila["total_tokens"]
    fila = {**fila, "acumulado": acumulado, "saldo_estimado": CUPO - acumulado}
    nuevo = not REGISTRO.exists()
    with REGISTRO.open("a", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=CAMPOS_REGISTRO)
        if nuevo:
            escritor.writeheader()
        escritor.writerow(fila)


# ---------------------------------------------------------------- lotes

def enviar_lote(peticiones: list):
    """Sube las peticiones como un lote y devuelve el objeto batch."""
    LOTES.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d-%H%M%S")
    entrada = LOTES / f"{marca}-input.jsonl"
    entrada.write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in peticiones),
                       encoding="utf-8")
    cliente = _cliente()
    with entrada.open("rb") as f:
        subido = cliente.files.create(file=f, purpose="batch")
    batch = cliente.batches.create(input_file_id=subido.id, endpoint="/v1/chat/completions",
                                   completion_window="24h")
    os.replace(entrada, LOTES / f"{batch.id}-input.jsonl")
    return batch


def procesar_lote(batch, encargos: dict) -> dict:
    """Descarga la salida de un lote terminado y guarda cada respuesta en la caché.

    encargos: {custom_id (= clave): {"consulta", "docs"}}.
    Devuelve {"respuestas": n, "errores": n, "cortadas": n, "tokens": n}.
    """
    cliente = _cliente()
    salida = ""
    if batch.output_file_id:
        salida = cliente.files.content(batch.output_file_id).text
        (LOTES / f"{batch.id}-output.jsonl").write_text(salida, encoding="utf-8")
    if batch.error_file_id:
        errores = cliente.files.content(batch.error_file_id).text
        (LOTES / f"{batch.id}-errors.jsonl").write_text(errores, encoding="utf-8")

    resumen = {"respuestas": 0, "errores": 0, "cortadas": 0, "tokens": 0}
    vistos = set()
    for linea in salida.splitlines():
        r = json.loads(linea)
        cid = r["custom_id"]
        encargo = encargos.get(cid)
        if encargo is None:
            continue
        vistos.add(cid)
        if r.get("error") or r["response"]["status_code"] != 200:
            resumen["errores"] += 1
            continue
        cuerpo = r["response"]["body"]
        eleccion = cuerpo["choices"][0]
        uso = cuerpo.get("usage") or {}
        cortada = eleccion.get("finish_reason") == "length"
        _escribir_json(CACHE / f"{cid}.json", {
            "clave": cid,
            "version_prompt": VERSION_PROMPT,
            "consulta": encargo["consulta"],
            "fuentes": [{k: d[k] for k in ("n", "id", "titulo", "url", "sitio")}
                        for d in encargo["docs"]],
            "respuesta": (eleccion["message"]["content"] or "").strip(),
            "finish_reason": eleccion.get("finish_reason"),
            "cortada": cortada,
            "usage": uso,
            "batch_id": batch.id,
            "fecha": datetime.now().isoformat(timespec="seconds"),
        })
        _registrar({
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "batch_id": batch.id, "clave": cid, "consulta": encargo["consulta"],
            "prompt_tokens": uso.get("prompt_tokens", 0),
            "completion_tokens": uso.get("completion_tokens", 0),
            "total_tokens": uso.get("total_tokens", 0),
            "finish_reason": eleccion.get("finish_reason"),
        })
        resumen["respuestas"] += 1
        resumen["cortadas"] += cortada
        resumen["tokens"] += uso.get("total_tokens", 0)
    resumen["errores"] += len(set(encargos) - vistos)  # peticiones sin ninguna línea de salida
    return resumen


# ---------------------------------------------------------------- uso desde la web

def _lista(datos: dict) -> dict:
    return {"estado": "lista", "clave": datos["clave"], "respuesta": datos["respuesta"],
            "fuentes": datos["fuentes"], "cortada": datos.get("cortada", False)}


def solicitar(consulta, sitio=None, categoria=None) -> dict:
    """Pide la respuesta para una búsqueda. No espera: devuelve el estado actual.

    estados: "lista", "procesando" (con "clave" para consultar después),
    "sin_documentos", "no_disponible" o "error" (con "mensaje").
    Las excepciones de Elasticsearch se propagan, igual que en buscar().
    """
    docs = contexto(consulta, sitio, categoria)
    if not docs:
        return {"estado": "sin_documentos", "mensaje": "No hay artículos con los que responder."}
    c = clave(consulta, docs)
    hecha = leer_cache(c)
    if hecha:
        return _lista(hecha)
    pendiente = PENDIENTES / f"{c}.json"
    if pendiente.exists() or pendiente.with_suffix(".fin").exists():
        return {"estado": "procesando", "clave": c}
    if not disponible():
        return {"estado": "no_disponible",
                "mensaje": "El asistente no está configurado (falta IRLAB_API_KEY). "
                           "La búsqueda funciona con normalidad."}

    # Reserva la clave antes de enviar para que dos clics seguidos no creen dos lotes.
    PENDIENTES.mkdir(parents=True, exist_ok=True)
    try:
        os.close(os.open(pendiente, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        return {"estado": "procesando", "clave": c}
    try:
        batch = enviar_lote([peticion(c, consulta, docs)])
    except Exception as e:  # noqa: BLE001 - cualquier fallo del LLM deja la búsqueda intacta
        pendiente.unlink(missing_ok=True)
        return {"estado": "error", "mensaje": _mensaje_error(e)}
    _escribir_json(pendiente, {"clave": c, "batch_id": batch.id, "consulta": consulta,
                               "docs": docs, "enviado": time.time()})
    return {"estado": "procesando", "clave": c}


def consultar(c: str) -> dict:
    """Estado de una respuesta pedida con solicitar(). Si el lote terminó, la guarda."""
    hecha = leer_cache(c)
    if hecha:
        return _lista(hecha)
    pendiente = PENDIENTES / f"{c}.json"
    encargo = _leer_json(pendiente)
    if encargo is None:
        if pendiente.exists() or pendiente.with_suffix(".fin").exists():
            return {"estado": "procesando", "clave": c}  # recién reservada o terminando
        return {"estado": "error", "mensaje": "No hay ninguna respuesta en curso para esta búsqueda."}

    try:
        batch = _cliente().batches.retrieve(encargo["batch_id"])
        if batch.status not in TERMINALES:
            if time.time() - encargo["enviado"] > LIMITE_ESPERA:
                _cliente().batches.cancel(batch.id)
                pendiente.unlink(missing_ok=True)
                return {"estado": "error", "mensaje": "El LLM está tardando demasiado. Inténtalo más tarde."}
            return {"estado": "procesando", "clave": c}
        if batch.status != "completed":
            pendiente.unlink(missing_ok=True)
            return {"estado": "error", "mensaje": f"El lote terminó como «{batch.status}». Vuelve a intentarlo."}

        # Solo una petición procesa el lote: la que consigue renombrar el fichero.
        fin = pendiente.with_suffix(".fin")
        try:
            os.rename(pendiente, fin)
        except OSError:
            return {"estado": "procesando", "clave": c}
        try:
            procesar_lote(batch, {c: encargo})
        finally:
            fin.unlink(missing_ok=True)
    except Exception as e:  # noqa: BLE001
        return {"estado": "error", "mensaje": _mensaje_error(e)}

    hecha = leer_cache(c)
    if hecha:
        return _lista(hecha)
    return {"estado": "error", "mensaje": "El LLM no devolvió respuesta para esta búsqueda."}


def _mensaje_error(e: Exception) -> str:
    nombre = type(e).__name__
    if nombre == "AuthenticationError":
        return "El token del LLM no es válido. La búsqueda funciona con normalidad."
    if nombre in ("APIConnectionError", "APITimeoutError"):
        return "No se pudo conectar con el LLM. La búsqueda funciona con normalidad."
    if nombre == "RateLimitError":
        return "Se ha agotado el cupo del LLM o hay demasiadas peticiones. La búsqueda funciona con normalidad."
    return "El LLM no está disponible ahora mismo. La búsqueda funciona con normalidad."


# ---------------------------------------------------------------- formato

RE_CITA = re.compile(r"\[(\d+)\]")


def citas(texto: str) -> list:
    """Números de artículo citados en la respuesta, en orden de aparición y sin repetir."""
    return list(dict.fromkeys(int(n) for n in RE_CITA.findall(texto)))
