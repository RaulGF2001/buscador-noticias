"""Arrancar desde la raíz con python -m flask --app web.app run.

Si existe un fichero .env en la raíz (ver .env.example), Flask lo carga al
arrancar; ahí va IRLAB_API_KEY para el asistente del LLM.
"""

import re

from elastic_transport import TransportError
from elasticsearch import ApiError
from flask import Flask, jsonify, render_template, request
from markupsafe import Markup, escape

from datos.preparar import CATEGORIAS, EXCLUIDAS, OTROS
from indice.busqueda import buscar
from llm import rag

app = Flask(__name__)
TEMAS = sorted(({tema for mapa in CATEGORIAS.values() for tema in mapa.values()} | {OTROS}) - EXCLUIDAS)
POR_PAGINA = 10
RE_CLAVE = re.compile(r"[0-9a-f]{16}")


@app.get("/")
def inicio():
    consulta = request.args.get("q", "").strip()
    sitio = request.args.get("sitio", "")
    categoria = request.args.get("categoria", "")
    pagina = max(1, min(1000, request.args.get("pagina", 1, type=int)))
    desde = (pagina - 1) * POR_PAGINA
    respuesta = None
    error = None

    if consulta:
        try:
            respuesta = buscar(consulta, sitio=sitio, categoria=categoria, desde=desde, tam=POR_PAGINA)
        except (ApiError, TransportError):
            app.logger.exception("Error al consultar el índice")
            error = "El buscador no está disponible. Vuelve a pulsar Buscar para reintentarlo."

    return render_template(
        "inicio.html", consulta=consulta, sitio=sitio, categoria=categoria,
        sitios=CATEGORIAS, temas=TEMAS, pagina=pagina, desde=desde,
        respuesta=respuesta, error=error,
    ), 503 if error else 200


# ------------------------------------------------------------ asistente (LLM)

def _html_respuesta(datos: dict) -> Markup:
    """Respuesta del LLM como HTML seguro: el texto se escapa y [n] pasa a enlace a la fuente."""
    fuentes = {f["n"]: f for f in datos["fuentes"]}

    def enlazar(m):
        f = fuentes.get(int(m.group(1)))
        if not f:
            return m.group(0)
        return (f'<a href="{escape(f["url"])}" target="_blank" rel="noopener" '
                f'title="{escape(f["titulo"])}">[{f["n"]}]</a>')

    parrafos = [p.strip() for p in datos["respuesta"].split("\n\n") if p.strip()]
    cuerpo = "".join(f"<p>{rag.RE_CITA.sub(enlazar, str(escape(p)))}</p>" for p in parrafos)
    if datos.get("cortada"):
        cuerpo += "<p class=\"nota\">La respuesta se ha recortado por el límite de longitud.</p>"
    lista = "".join(
        f'<li>[{f["n"]}] <a href="{escape(f["url"])}" target="_blank" rel="noopener">'
        f'{escape(f["titulo"])}</a> · {escape(f["sitio"])}</li>'
        for f in datos["fuentes"])
    return Markup(f"{cuerpo}<p class=\"nota\">Fuentes consultadas:</p><ol class=\"fuentes-ia\">{lista}</ol>")


def _para_web(estado: dict):
    if estado["estado"] == "lista":
        return jsonify(estado="lista", html=str(_html_respuesta(estado)))
    return jsonify({k: estado[k] for k in ("estado", "clave", "mensaje") if k in estado})


@app.post("/respuesta")
def respuesta():
    consulta = request.form.get("q", "").strip()
    if not consulta:
        return jsonify(estado="error", mensaje="Falta la búsqueda."), 400
    try:
        estado = rag.solicitar(consulta, request.form.get("sitio") or None,
                               request.form.get("categoria") or None)
    except (ApiError, TransportError):
        app.logger.exception("Error al consultar el índice para el asistente")
        return jsonify(estado="error", mensaje="El buscador no está disponible."), 503
    return _para_web(estado)


@app.get("/respuesta/<clave>")
def estado_respuesta(clave):
    if not RE_CLAVE.fullmatch(clave):
        return jsonify(estado="error", mensaje="Clave no válida."), 400
    return _para_web(rag.consultar(clave))
