"""Búsqueda sobre el índice de noticias. Es la interfaz que usa la web.

    from indice.busqueda import buscar
    res = buscar("gafas inteligentes apple", sitio="Xataka", categoria="Dispositivos")

Devuelve:
    {"total": int,
     "resultados": [{"id", "titulo", "fragmento", "url", "sitio", "fecha",
                     "categoria", "texto", "puntuacion"}, ...]}

- "fragmento" es HTML: el texto viene escapado y los términos encontrados
  van entre <mark>...</mark>, de modo que la web puede mostrarlo tal cual.
- Si Elasticsearch no responde, se lanza la excepción del cliente; la web
  debe capturarla y mostrar el estado de error.

Modos:
    "base"      match sobre el campo texto (punto de comparación).
    "mejorada"  titulo^3, subtitulo^2 y texto; mayoría de términos obligatoria;
                bonificación por frase; "entre comillas" = frase exacta;
                sinónimos al buscar (GTA 6 = GTA VI, IA = inteligencia artificial).

Uso por línea de comandos, para probar consultas:
    python indice/busqueda.py "coche eléctrico" --modo base --sitio Hipertextual
"""

import argparse
import os
import re
from pathlib import Path

from elasticsearch import Elasticsearch

try:  # .env de la raíz (ver .env.example); no sustituye variables ya definidas
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass

ES_URL = os.environ.get("ES_URL", "http://localhost:9200")
INDICE = os.environ.get("ES_INDICE", "noticias")
MODOS = ("base", "mejorada")
LONGITUD_FRAGMENTO = 200

_es = None


def _cliente() -> Elasticsearch:
    global _es
    if _es is None:
        _es = Elasticsearch(ES_URL)
    return _es


def _consulta_base(consulta: str) -> dict:
    # Analizador explícito sin sinónimos: la base es la búsqueda más simple posible.
    return {"match": {"texto": {"query": consulta, "analyzer": "es_texto"}}}


CAMPOS_MEJORADA = ["titulo^3", "subtitulo^2", "texto"]
RE_FRASE = re.compile(r'"([^"]+)"')


def _consulta_mejorada(consulta: str) -> dict:
    """Combina campos con pesos, exige la mayoría de los términos y premia las frases.

    - Lo que el usuario pone entre comillas se exige como frase exacta.
    - El resto se busca en titulo (x3), subtitulo (x2) y texto. Con 1-2 términos
      se exigen todos; con más, el 75 %.
    - Si los términos aparecen juntos (con hasta 2 palabras entre medias), suma.
    - Usa el analizador de búsqueda del mapping (es_busqueda), que añade
      sinónimos: "GTA 6" = "GTA VI", "IA" = "inteligencia artificial".
    """
    frases = [f.strip() for f in RE_FRASE.findall(consulta) if f.strip()]
    libre = RE_FRASE.sub(" ", consulta).replace('"', " ").strip()

    must, should = [], []
    for frase in frases:
        must.append({"multi_match": {"query": frase, "type": "phrase", "fields": CAMPOS_MEJORADA}})
    if libre:
        must.append({"multi_match": {
            "query": libre,
            "type": "best_fields",
            "fields": CAMPOS_MEJORADA,
            "tie_breaker": 0.3,
            "minimum_should_match": "2<75%",
        }})
        should.append({"multi_match": {
            "query": libre, "type": "phrase", "slop": 2, "fields": CAMPOS_MEJORADA,
        }})
    if not must:  # p. ej. la consulta es solo '""': sin esto devolvería todo el índice
        return {"match_none": {}}
    return {"bool": {"must": must, "should": should}}


def _filtros(sitio, categoria) -> list:
    filtros = []
    if sitio:
        filtros.append({"term": {"sitio": sitio}})
    if categoria:
        filtros.append({"term": {"categoria": categoria}})
    return filtros


def buscar(consulta, sitio=None, categoria=None, modo="mejorada", desde=0, tam=10) -> dict:
    if modo not in MODOS:
        raise ValueError(f"modo debe ser uno de {MODOS}, no {modo!r}")
    consulta = (consulta or "").strip()
    if not consulta:
        return {"total": 0, "resultados": []}

    principal = _consulta_base(consulta) if modo == "base" else _consulta_mejorada(consulta)
    query = {"bool": {"must": [principal], "filter": _filtros(sitio, categoria)}}

    res = _cliente().search(
        index=INDICE,
        query=query,
        from_=desde,
        size=tam,
        track_total_hits=True,
        highlight={
            "encoder": "html",
            "pre_tags": ["<mark>"],
            "post_tags": ["</mark>"],
            "fields": {
                "texto": {
                    "fragment_size": LONGITUD_FRAGMENTO,
                    "number_of_fragments": 1,
                    "no_match_size": LONGITUD_FRAGMENTO,
                }
            },
        },
    )

    resultados = []
    for hit in res["hits"]["hits"]:
        doc = hit["_source"]
        fragmento = hit.get("highlight", {}).get("texto", [""])[0]
        resultados.append({
            "id": doc["id"],
            "titulo": doc["titulo"],
            "fragmento": fragmento,
            "url": doc["url"],
            "sitio": doc["sitio"],
            "fecha": doc["fecha"],
            "categoria": doc["categoria"],
            "texto": doc["texto"],
            "puntuacion": hit["_score"],
        })
    return {"total": res["hits"]["total"]["value"], "resultados": resultados}


def pasajes(consulta, ids, longitud=600) -> dict:
    """Para cada id, el trozo de texto (texto plano, sin HTML) que mejor encaja con la consulta.

    Lo usa el LLM: el artículo entero es demasiado largo para el prompt (mediana
    ~3 900 caracteres), así que se envía título, subtítulo y este pasaje.
    Devuelve {id: {"titulo", "subtitulo", "url", "sitio", "fecha", "pasaje"}}.
    """
    if not ids:
        return {}
    principal = _consulta_mejorada((consulta or "").strip())
    res = _cliente().search(
        index=INDICE,
        # should en vez de must: se devuelven todos los ids aunque alguno no encaje.
        query={"bool": {"filter": [{"ids": {"values": list(ids)}}], "should": [principal]}},
        size=len(ids),
        source=["titulo", "subtitulo", "url", "sitio", "fecha", "texto"],
        highlight={
            "pre_tags": [""],
            "post_tags": [""],
            "highlight_query": principal,
            "fields": {
                "texto": {
                    "fragment_size": longitud,
                    "number_of_fragments": 1,
                    "no_match_size": longitud,
                }
            },
        },
    )
    salida = {}
    for hit in res["hits"]["hits"]:
        doc = hit["_source"]
        pasaje = hit.get("highlight", {}).get("texto", [doc["texto"][:longitud]])[0]
        salida[hit["_id"]] = {
            "titulo": doc["titulo"],
            "subtitulo": doc.get("subtitulo") or "",
            "url": doc["url"],
            "sitio": doc["sitio"],
            "fecha": doc["fecha"],
            "pasaje": " ".join(pasaje.split()),
        }
    return salida


def _main():
    p = argparse.ArgumentParser(description="Prueba una consulta sobre el índice.")
    p.add_argument("consulta")
    p.add_argument("--modo", choices=MODOS, default="base")
    p.add_argument("--sitio")
    p.add_argument("--categoria")
    p.add_argument("-n", type=int, default=5, help="número de resultados (5 por defecto)")
    a = p.parse_args()

    res = buscar(a.consulta, a.sitio, a.categoria, a.modo, tam=a.n)
    print(f"{res['total']} resultados para {a.consulta!r} (modo {a.modo})\n")
    for i, r in enumerate(res["resultados"], 1):
        print(f"{i}. [{r['sitio']} | {r['categoria']}] {r['titulo']}  ({r['puntuacion']:.2f})")
        print(f"   {r['url']}")
        print(f"   {r['fragmento']}\n")


if __name__ == "__main__":
    _main()
