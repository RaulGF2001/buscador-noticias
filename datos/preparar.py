"""Une y prepara los .jsonl de los spiders en datos/datos.jsonl.

Uso (desde la raíz del repositorio):
    python datos/preparar.py              # corpus completo si existe; si no, la muestra
    python datos/preparar.py --muestra    # fuerza la muestra de datos/muestra/

Pasos:
  1. Lee crawler/xataka.jsonl y crawler/hipertextual.jsonl, la salida completa
     de los spiders, que no se versiona. Si no existen, lee la muestra de
     datos/muestra/ (artículos inventados, mismo esquema).
  2. Descarta documentos sin los campos obligatorios.
  3. Asigna una categoría común (la original se guarda en categoria_origen)
     y excluye "Cultura y curiosidades".
  4. Limpia el ruido del texto (tuits incrustados, enlaces t.co y YouTube).
  5. Recorta los subtítulos truncados a la última frase completa.
  6. Unifica las fechas a ISO 8601 en UTC.
  7. Elimina duplicados por id y por texto idéntico.
  8. Escribe datos/datos.jsonl y muestra los recuentos.
"""

import collections
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NOMBRES = ["xataka.jsonl", "hipertextual.jsonl"]
FICTICIO = "Ejemplo ficticio"  # sitio de los artículos inventados de la muestra
# Corpus completo (salida de los spiders, no se versiona) y muestra ficticia del repositorio.
COMPLETO = [RAIZ / "crawler" / n for n in NOMBRES]
MUESTRA = [RAIZ / "datos" / "muestra" / "ejemplo.jsonl"]


def entradas(usar_muestra: bool = False) -> list:
    """El corpus completo si existe (y no se pide la muestra); si no, la muestra."""
    if not usar_muestra and all(r.exists() for r in COMPLETO):
        return COMPLETO
    return MUESTRA
SALIDA = RAIZ / "datos" / "datos.jsonl"

OBLIGATORIOS = ("id", "titulo", "texto", "url", "sitio", "fecha")

IA = "Inteligencia artificial"
DISPOSITIVOS = "Dispositivos"
SOFTWARE = "Software y servicios"
SEGURIDAD = "Seguridad y privacidad"
VIDEOJUEGOS = "Videojuegos"
MOVILIDAD = "Movilidad y energía"
EMPRESAS = "Empresas y economía"
CIENCIA = "Ciencia y salud"
CULTURA = "Cultura y curiosidades"
OTROS = "Otros"

EXCLUIDAS = {CULTURA}
COMUNES = (IA, DISPOSITIVOS, SOFTWARE, SEGURIDAD, VIDEOJUEGOS, MOVILIDAD, EMPRESAS, CIENCIA)

# Categoría de origen (tal como sale del spider) -> categoría común.
CATEGORIAS = {
    FICTICIO: {c: c for c in COMUNES},  # la muestra ya usa las categorías comunes
    "Xataka": {
        "robotica-e-ia": IA,
        "analisis": DISPOSITIVOS,  # análisis de productos
        "moviles": DISPOSITIVOS,
        "telefono-movil": DISPOSITIVOS,
        "ordenadores": DISPOSITIVOS,
        "componentes": DISPOSITIVOS,
        "televisores": DISPOSITIVOS,
        "audio": DISPOSITIVOS,
        "tablets": DISPOSITIVOS,
        "tablet": DISPOSITIVOS,
        "router": DISPOSITIVOS,
        "otros-dispositivos": DISPOSITIVOS,
        "perifericos": DISPOSITIVOS,
        "domotica": DISPOSITIVOS,
        "domotica-1": DISPOSITIVOS,
        "accesorios": DISPOSITIVOS,
        "wearables": DISPOSITIVOS,
        "fotografia-y-video": DISPOSITIVOS,
        "makers": DISPOSITIVOS,
        "aplicaciones": SOFTWARE,
        "servicios": SOFTWARE,
        "seguridad": SEGURIDAD,
        "privacidad": SEGURIDAD,
        "videojuegos": VIDEOJUEGOS,
        "consolas-de-sobremesa": VIDEOJUEGOS,
        "movilidad": MOVILIDAD,
        "energia": MOVILIDAD,
        "transporte": MOVILIDAD,
        "empresas-y-economia": EMPRESAS,
        "criptomonedas": EMPRESAS,
        "legislacion-y-derechos": EMPRESAS,
        "ecologia-y-naturaleza": CIENCIA,
        "espacio": CIENCIA,
        "medicina-y-salud": CIENCIA,
        "investigacion": CIENCIA,
        "materiales": CIENCIA,
        "ingenieria-y-megaconstrucciones": CIENCIA,
        "magnet": CULTURA,
        "cine-y-tv": CULTURA,
        "streaming": CULTURA,
        "musica": CULTURA,
        "literatura-comics-y-juegos": CULTURA,
        # No describen un tema: n, xataka, mexico, basics, eventos,
        # historia-tecnologica -> OTROS (valor por defecto).
    },
    "Hipertextual": {
        "Inteligencia artificial": IA,
        "Apple": DISPOSITIVOS,
        "Mobile": DISPOSITIVOS,
        "Hardware": DISPOSITIVOS,
        "Análisis": DISPOSITIVOS,
        "Software": SOFTWARE,
        "Internet": SOFTWARE,
        "Guías": SOFTWARE,
        "Seguridad": SEGURIDAD,
        "Videojuegos": VIDEOJUEGOS,
        "Movilidad": MOVILIDAD,
        # "Tecnología" es genérica -> OTROS (valor por defecto).
    },
}
SIN_MAPEO_ESPERADO = {"n", "xataka", "mexico", "basics", "eventos",
                      "historia-tecnologica", "Tecnología"}

# Ruido de tuits incrustados: "pic.twitter.com/xxx— Nombre (@usuario) October 29, 2026"
RE_FIRMA_TUIT = re.compile(
    r"(?:pic\.twitter\.com/\w+\s*)?—\s*[^—()]{1,80}\(@\w+\)\s+[A-Z][a-z]+ \d{1,2}, \d{4}"
)
RE_PIC_TWITTER = re.compile(r"pic\.twitter\.com/\w+")
RE_TCO = re.compile(r"https?://t\.co/\w+")
RE_YOUTUBE = re.compile(r"https?://(?:www\.)?(?:youtube\.com/watch\?v=|youtu\.be/)[\w-]+\S*")
RE_ESPACIOS = re.compile(r"\s+")

RE_TRUNCADO = re.compile(r"\s*(?:\[…\]|\[\.\.\.\]|\.\.\.|…)\s*$")


def limpiar_texto(texto: str) -> str:
    texto = RE_FIRMA_TUIT.sub(" ", texto)
    texto = RE_PIC_TWITTER.sub(" ", texto)
    texto = RE_TCO.sub(" ", texto)
    texto = RE_YOUTUBE.sub(" ", texto)
    return RE_ESPACIOS.sub(" ", texto).strip()


def recortar_subtitulo(subtitulo: str) -> str:
    """Si el subtítulo acaba en '...' o '[…]', lo corta en la última frase completa."""
    subtitulo = (subtitulo or "").strip()
    if not RE_TRUNCADO.search(subtitulo):
        return subtitulo
    sin_marca = RE_TRUNCADO.sub("", subtitulo)
    corte = max(sin_marca.rfind(". "), sin_marca.rfind("? "), sin_marca.rfind("! "))
    if corte > 0:
        return sin_marca[: corte + 1]
    if sin_marca.endswith((".", "?", "!")):
        return sin_marca
    return sin_marca + "…"  # una sola frase incompleta: se marca como truncada


def normalizar_fecha(fecha: str) -> str:
    dt = datetime.fromisoformat(fecha)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    stats = collections.Counter()
    sin_mapeo = collections.Counter()
    vistos_id, vistos_texto = set(), set()
    salida = []

    rutas = entradas(usar_muestra="--muestra" in sys.argv[1:])
    origen_datos = "corpus completo" if rutas == COMPLETO else "muestra incluida en el repositorio"
    print(f"Leyendo {origen_datos}: {', '.join(str(r.relative_to(RAIZ)) for r in rutas)}\n")
    for ruta in rutas:
        with ruta.open(encoding="utf-8") as f:
            for linea in f:
                if not linea.strip():
                    continue
                doc = json.loads(linea)
                sitio = doc.get("sitio", "?")
                stats[f"{sitio}: leídos"] += 1

                if any(not doc.get(c) for c in OBLIGATORIOS):
                    stats[f"{sitio}: descartados por campos vacíos"] += 1
                    continue

                origen = doc.get("categoria") or ""
                categoria = CATEGORIAS.get(sitio, {}).get(origen)
                if categoria is None:
                    categoria = OTROS
                    if origen not in SIN_MAPEO_ESPERADO:
                        sin_mapeo[f"{sitio}: {origen!r}"] += 1
                if categoria in EXCLUIDAS:
                    stats[f"{sitio}: excluidos ({categoria})"] += 1
                    continue

                texto = limpiar_texto(doc["texto"])
                if doc["id"] in vistos_id:
                    stats[f"{sitio}: duplicados por id"] += 1
                    continue
                if texto in vistos_texto:
                    stats[f"{sitio}: duplicados por texto"] += 1
                    continue
                vistos_id.add(doc["id"])
                vistos_texto.add(texto)

                if texto != RE_ESPACIOS.sub(" ", doc["texto"]).strip():
                    stats[f"{sitio}: textos con ruido eliminado"] += 1
                subtitulo = recortar_subtitulo(doc.get("subtitulo", ""))
                if subtitulo != (doc.get("subtitulo") or "").strip():
                    stats[f"{sitio}: subtítulos recortados"] += 1

                salida.append({
                    "id": doc["id"],
                    "titulo": doc["titulo"].strip(),
                    "subtitulo": subtitulo,
                    "texto": texto,
                    "url": doc["url"],
                    "sitio": sitio,
                    "fecha": normalizar_fecha(doc["fecha"]),
                    "categoria": categoria,
                    "categoria_origen": origen,
                    "etiquetas": doc.get("etiquetas") or [],
                    "autor": (doc.get("autor") or "").strip(),
                })
                stats[f"{sitio}: escritos"] += 1

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with SALIDA.open("w", encoding="utf-8") as f:
        for doc in salida:
            f.write(json.dumps(doc, ensure_ascii=False) + "\n")

    print(f"Escrito {SALIDA.relative_to(RAIZ)}: {len(salida)} documentos\n")
    for clave in sorted(stats):
        print(f"  {clave}: {stats[clave]}")
    print("\nDocumentos por categoría común y sitio:")
    por_cat = collections.Counter((d["categoria"], d["sitio"]) for d in salida)
    for cat in sorted({c for c, _ in por_cat}):
        partes = ", ".join(f"{s} {n}" for (c, s), n in sorted(por_cat.items()) if c == cat)
        print(f"  {cat}: {partes}")
    if sin_mapeo:
        print("\nAVISO: categorías de origen sin mapear (asignadas a 'Otros'):")
        for clave, n in sin_mapeo.most_common():
            print(f"  {clave}: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
