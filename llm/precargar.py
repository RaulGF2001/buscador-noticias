"""Genera en un solo lote las respuestas del LLM para varias consultas y las deja en la caché.

Sirve para dos cosas:
    - Lote piloto: medir el consumo real del prompt con 3-5 consultas.
    - Demo: precargar las respuestas para que en la presentación salgan al instante
      y no dependan del servidor ni del cupo.

Por defecto solo estima el coste y no envía nada; para enviar hay que añadir --enviar.

    python -m llm.precargar --ids C1 C4 C7            # estimación
    python -m llm.precargar --ids C1 C4 C7 --enviar   # lote piloto
    python -m llm.precargar --todas --enviar          # las 10 consultas de evaluación
    python -m llm.precargar --consulta "coche eléctrico" --enviar

Las consultas salen de indice/consultas.json (sin filtros de sitio ni categoría,
igual que la búsqueda sin filtros de la web). Las que ya están en caché se saltan.
"""

import argparse
import json
import time
from pathlib import Path

from llm import rag

CONSULTAS = Path(__file__).resolve().parent.parent / "indice" / "consultas.json"
POLL_SECONDS = 15


def _cargar_entorno():
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    grupo = p.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--ids", nargs="+", help="ids de indice/consultas.json (C1, C2...)")
    grupo.add_argument("--todas", action="store_true", help="todas las consultas de evaluación")
    grupo.add_argument("--consulta", action="append", help="consulta libre (se puede repetir)")
    p.add_argument("--enviar", action="store_true", help="enviar el lote (sin esto solo se estima)")
    a = p.parse_args()

    _cargar_entorno()
    if a.consulta:
        consultas = a.consulta
    else:
        todas = json.loads(CONSULTAS.read_text(encoding="utf-8"))
        elegidas = todas if a.todas else [c for c in todas if c["id"] in set(a.ids)]
        if not a.todas and len(elegidas) != len(set(a.ids)):
            raise SystemExit(f"Algún id no existe en {CONSULTAS.name}: {a.ids}")
        consultas = [c["consulta"] for c in elegidas]

    encargos, peticiones, estimado = {}, [], 0
    for consulta in consultas:
        docs = rag.contexto(consulta)
        if not docs:
            print(f"- {consulta!r}: sin resultados, se omite")
            continue
        c = rag.clave(consulta, docs)
        if rag.leer_cache(c) or c in encargos:
            print(f"- {consulta!r}: ya en caché")
            continue
        coste = rag.tokens_estimados(consulta, docs)
        estimado += coste
        print(f"- {consulta!r}: ~{coste} tokens")
        encargos[c] = {"consulta": consulta, "docs": docs}
        peticiones.append(rag.peticion(c, consulta, docs))

    print(f"\n{len(peticiones)} peticiones, ~{estimado} tokens como máximo "
          f"({estimado / rag.CUPO:.1%} del cupo de {rag.CUPO}).")
    if not peticiones or not a.enviar:
        if peticiones:
            print("No se ha enviado nada. Añade --enviar para lanzar el lote.")
        return
    if not rag.disponible():
        raise SystemExit("Falta la variable IRLAB_API_KEY (o el fichero .env).")

    batch = rag.enviar_lote(peticiones)
    print(f"Lote {batch.id} enviado. Estado: {batch.status}")
    cliente = rag._cliente()
    while batch.status not in rag.TERMINALES:
        time.sleep(POLL_SECONDS)
        batch = cliente.batches.retrieve(batch.id)
        print(f"Estado: {batch.status}  {batch.request_counts}")
    if batch.status != "completed":
        raise SystemExit(f"El lote terminó como '{batch.status}': {batch.errors}")

    r = rag.procesar_lote(batch, encargos)
    print(f"\nRespuestas: {r['respuestas']}  errores: {r['errores']}  "
          f"cortadas (finish_reason=length): {r['cortadas']}  tokens gastados: {r['tokens']}")
    for c, e in encargos.items():
        hecha = rag.leer_cache(c)
        if hecha:
            print(f"\n## {e['consulta']}\n{hecha['respuesta']}")


if __name__ == "__main__":
    main()
