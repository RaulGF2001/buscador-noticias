"""Compara la búsqueda base y la mejorada sobre las consultas de prueba.

Uso (desde la raíz, con el índice cargado):
    python indice/comparar.py

Lee indice/consultas.json y indice/juicios.json, ejecuta cada consulta en
los dos modos y escribe docs/comparacion.md con:
  - P@5, P@10 y AP@10 por consulta y su media,
  - los 5 primeros resultados de cada modo, marcados como relevantes o no.

juicios.json solo lista los relevantes: todo lo demás cuenta como no relevante.
Si se cambia la búsqueda, conviene revisar a mano los documentos nuevos que
entren en los 10 primeros y añadirlos a juicios.json si son relevantes.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from indice.busqueda import buscar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
CONSULTAS = RAIZ / "indice" / "consultas.json"
JUICIOS = RAIZ / "indice" / "juicios.json"
SALIDA = RAIZ / "docs" / "comparacion.md"
MODOS = ("base", "mejorada")


def precision(ids, relevantes, k):
    return sum(1 for i in ids[:k] if i[:8] in relevantes) / k


def ap(ids, relevantes, k=10):
    """Precisión media en los k primeros (AP@k): premia que los relevantes salgan arriba."""
    aciertos, suma = 0, 0.0
    for pos, i in enumerate(ids[:k], 1):
        if i[:8] in relevantes:
            aciertos += 1
            suma += aciertos / pos
    return suma / min(len(relevantes), k) if relevantes else 0.0


def main() -> int:
    consultas = json.loads(CONSULTAS.read_text(encoding="utf-8"))
    juicios = {k: set(v) for k, v in json.loads(JUICIOS.read_text(encoding="utf-8")).items()
               if not k.startswith("_")}

    filas, detalle = [], []
    medias = {m: [0.0, 0.0, 0.0] for m in MODOS}

    for c in consultas:
        rel = juicios.get(c["id"], set())
        res = {m: buscar(c["consulta"], categoria=c.get("categoria"), sitio=c.get("sitio"),
                         modo=m, tam=10) for m in MODOS}
        fila = [c["id"], f"`{c['consulta']}`" + (f" (categoría: {c['categoria']})" if c.get("categoria") else ""),
                str(len(rel))]
        for m in MODOS:
            ids = [r["id"] for r in res[m]["resultados"]]
            p5, p10, ap10 = precision(ids, rel, 5), precision(ids, rel, 10), ap(ids, rel)
            medias[m][0] += p5
            medias[m][1] += p10
            medias[m][2] += ap10
            sitios = [r["sitio"] for r in res[m]["resultados"][:5]]
            fila += [f"{p5:.1f}", f"{p10:.1f}", f"{ap10:.2f}", f"{sitios.count('Xataka')}/{sitios.count('Hipertextual')}",
                     str(res[m]["total"])]
        filas.append(fila)

        detalle.append(f"\n### {c['id']}. `{c['consulta']}`\n\n*Necesidad:* {c['necesidad']} "
                       f"Documentos relevantes conocidos: {len(rel)}.\n")
        detalle.append("| # | Base | Mejorada |\n|---|---|---|")
        for i in range(5):
            celdas = []
            for m in MODOS:
                rs = res[m]["resultados"]
                if i < len(rs):
                    r = rs[i]
                    marca = "✓" if r["id"][:8] in rel else "✗"
                    titulo = r["titulo"].replace("|", "/")
                    celdas.append(f"{marca} [{r['sitio']}] {titulo[:90]}")
                else:
                    celdas.append("—")
            detalle.append(f"| {i + 1} | {celdas[0]} | {celdas[1]} |")

    n = len(consultas)
    lineas = [
        "# Comparación de la búsqueda base y la mejorada",
        "",
        "Generado por `indice/comparar.py` a partir de `indice/consultas.json` y `indice/juicios.json`. "
        "No editar a mano: volver a ejecutar el script.",
        "",
        "- **Base:** `match` sobre `texto`.",
        "- **Mejorada:** `titulo^3`, `subtitulo^2` y `texto`; mayoría de términos obligatoria (`2<75%`); "
        "bonificación por frase (`slop` 2); sinónimos al buscar.",
        "- **Rel.:** documentos relevantes conocidos (limita el P@k máximo: con 1 relevante, P@5 no pasa de 0,2). "
        "**P@k:** proporción de relevantes entre los k primeros. "
        "**AP@10:** precisión media en los 10 primeros; sube si los relevantes salen antes. "
        "**X/H:** documentos de Xataka / Hipertextual entre los 5 primeros. **Total:** documentos que encajan.",
        "",
        "| Consulta | | Rel. | P@5 base | P@10 base | AP@10 base | X/H base | Total base "
        "| P@5 mej. | P@10 mej. | AP@10 mej. | X/H mej. | Total mej. |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    lineas += ["| " + " | ".join(f) + " |" for f in filas]
    b, mj = medias["base"], medias["mejorada"]
    lineas.append(f"| **Media** | | | **{b[0] / n:.2f}** | **{b[1] / n:.2f}** | **{b[2] / n:.2f}** | | "
                  f"| **{mj[0] / n:.2f}** | **{mj[1] / n:.2f}** | **{mj[2] / n:.2f}** | | |")
    lineas.append("\n## Los 5 primeros resultados de cada consulta\n\n✓ relevante · ✗ no relevante")
    lineas += detalle

    SALIDA.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"Escrito {SALIDA.relative_to(RAIZ)}")
    for m in MODOS:
        print(f"  {m}: P@5 {medias[m][0] / n:.2f}, P@10 {medias[m][1] / n:.2f}, MAP@10 {medias[m][2] / n:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
