"""Reconstruye el índice de Elasticsearch desde datos/datos.jsonl.

Uso (desde la raíz del repositorio, con Elasticsearch levantado):
    docker compose up -d
    python datos/preparar.py      # si datos/datos.jsonl no existe o ha cambiado
    python indice/reindex.py

Borra el índice si existe, lo crea con indice/mapping.json, carga los
documentos con bulk (usando el campo id como _id) y comprueba los recuentos.

Variables de entorno opcionales (también se pueden poner en el .env de la raíz):
    ES_URL     (por defecto http://localhost:9200)
    ES_INDICE  (por defecto noticias)
"""

import json
import os
import sys
from collections import Counter
from pathlib import Path

from elasticsearch import Elasticsearch, helpers

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos" / "datos.jsonl"
MAPPING = RAIZ / "indice" / "mapping.json"

try:  # .env de la raíz (ver .env.example); no sustituye variables ya definidas
    from dotenv import load_dotenv
    load_dotenv(RAIZ / ".env")
except ImportError:
    pass

ES_URL = os.environ.get("ES_URL", "http://localhost:9200")
INDICE = os.environ.get("ES_INDICE", "noticias")


def leer_documentos():
    with DATOS.open(encoding="utf-8") as f:
        for linea in f:
            if linea.strip():
                yield json.loads(linea)


def main() -> int:
    if not DATOS.exists():
        print(f"No existe {DATOS.relative_to(RAIZ)}. Ejecuta antes: python datos/preparar.py")
        return 1

    es = Elasticsearch(ES_URL)
    try:
        es.info()
    except Exception as e:  # conexión rechazada, timeout...
        print(f"No se puede conectar con Elasticsearch en {ES_URL}: {e}")
        print("¿Está levantado? docker compose up -d")
        return 1

    config = json.loads(MAPPING.read_text(encoding="utf-8"))

    if es.indices.exists(index=INDICE):
        es.indices.delete(index=INDICE)
        print(f"Índice '{INDICE}' borrado.")
    es.indices.create(index=INDICE, settings=config["settings"], mappings=config["mappings"])
    print(f"Índice '{INDICE}' creado con {MAPPING.relative_to(RAIZ)}.")

    esperados = Counter()

    def acciones():
        for doc in leer_documentos():
            esperados[doc["sitio"]] += 1
            yield {"_index": INDICE, "_id": doc["id"], "_source": doc}

    cargados, errores = helpers.bulk(es, acciones(), raise_on_error=False)
    es.indices.refresh(index=INDICE)
    print(f"Cargados {cargados} documentos; errores: {len(errores)}.")
    for err in errores[:5]:
        print("  ", err)

    # Comprobación: recuentos por sitio en el índice frente al fichero.
    res = es.search(
        index=INDICE,
        size=0,
        track_total_hits=True,
        aggs={
            "sitio": {"terms": {"field": "sitio"}},
            "categoria": {"terms": {"field": "categoria", "size": 20}},
        },
    )
    total = res["hits"]["total"]["value"]
    en_indice = {b["key"]: b["doc_count"] for b in res["aggregations"]["sitio"]["buckets"]}

    print(f"\nTotal en el índice: {total} (en el fichero: {sum(esperados.values())})")
    ok = total == sum(esperados.values()) and not errores
    for sitio in sorted(esperados):
        n = en_indice.get(sitio, 0)
        ok &= n == esperados[sitio]
        print(f"  {sitio}: {n} (esperados {esperados[sitio]})")
    print("Por categoría:")
    for b in res["aggregations"]["categoria"]["buckets"]:
        print(f"  {b['key']}: {b['doc_count']}")

    print("\nOK" if ok else "\nERROR: los recuentos no coinciden")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
