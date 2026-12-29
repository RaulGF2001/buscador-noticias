import hashlib
import html
import json

from scrapy.spiders import SitemapSpider

TIPOS_ARTICULO = {"NewsArticle", "Article", "BlogPosting", "ReportageNewsArticle", "AnalysisNewsArticle"}

# Lista blanca de carpetas de tecnología (primer segmento de la URL)
SECCIONES_TECNOLOGIA = {
    "apple", "inteligencia-artificial", "mobile", "software", "tecnologia",
    "hardware", "seguridad", "internet", "guias", "videojuegos",  
    "movilidad", "analisis",
}

DESDE = "2026-10-01"   # inclusive
HASTA = "2026-11-01"   # exclusivo

# Selector del cuerpo en el HTML. None = usar articleBody del JSON-LD.
# Rellenar tras la inspección, p. ej. "div.entry-content"
CONTENEDOR_CUERPO = None


class HipertextualSpider(SitemapSpider):
    name = "hipertextual"
    allowed_domains = ["hipertextual.com"]
    custom_settings = {"CLOSESPIDER_ITEMCOUNT": 1000}

    sitemap_urls = ["https://hipertextual.com/sitemap_index.xml"]
    sitemap_follow = [r"/post-sitemap8\.xml", r"/post-sitemap\.xml"]

    def sitemap_filter(self, entries):
        for entry in entries:
            loc = entry.get("loc", "")
            if loc.endswith(".xml"):      # entradas del índice: dejar pasar
                yield entry
                continue
            if self._carpeta(loc) not in SECCIONES_TECNOLOGIA:
                continue
            lastmod = entry.get("lastmod")
            if lastmod and lastmod < DESDE:   # comparación de texto ISO
                continue
            yield entry

    def parse(self, response):
        ld = self._articulo_jsonld(response)
        og_type = self._meta(response, "og:type")
        if not ld and og_type != "article":
            return
        ld = ld or {}

        url = response.css('link[rel="canonical"]::attr(href)').get() or response.url
        if self._carpeta(url) not in SECCIONES_TECNOLOGIA:
            return

        seccion = self._primero(ld.get("articleSection"))
        if seccion == "Patrocinado":
            return

        # lastmod no es la fecha de publicación: se comprueba aquí
        fecha = self._meta(response, "article:published_time") or ld.get("datePublished")
        if not fecha or not (DESDE <= fecha < HASTA):
            return

        texto = self._texto_html(response) or ld.get("articleBody")
        if not texto:
            return

        yield {
            "id": hashlib.sha1(url.encode("utf-8")).hexdigest(),
            "titulo": self._limpiar(self._meta(response, "og:title") or ld.get("headline")),
            "subtitulo": self._limpiar(self._meta(response, "og:description") or ld.get("description")),
            "texto": self._limpiar(texto),
            "url": url,
            "sitio": "Hipertextual",
            "fecha": fecha,
            "categoria": seccion or self._carpeta(url),
            "etiquetas": self._etiquetas(response, ld),
            "autor": self._autor(ld) or response.css('meta[name="author"]::attr(content)').get(),
        }

    # ---------- utilidades ----------

    def _carpeta(self, url):
        partes = url.split("/")
        return partes[3] if len(partes) > 3 else ""

    def _meta(self, response, prop):
        return response.css(f'meta[property="{prop}"]::attr(content)').get()

    def _articulo_jsonld(self, response):
        for bloque in response.css('script[type="application/ld+json"]::text').getall():
            try:
                datos = json.loads(bloque)
            except json.JSONDecodeError:
                continue
            candidatos = datos if isinstance(datos, list) else [datos]
            for obj in list(candidatos):
                if isinstance(obj, dict) and "@graph" in obj:
                    candidatos.extend(obj["@graph"])
            for obj in candidatos:
                if not isinstance(obj, dict):
                    continue
                tipo = obj.get("@type")
                tipos = set(tipo) if isinstance(tipo, list) else {tipo}
                if tipos & TIPOS_ARTICULO:
                    return obj
        return None

    def _texto_html(self, response):
        if not CONTENEDOR_CUERPO:
            return None
        parrafos = []
        for p in response.css(f"{CONTENEDOR_CUERPO} > p, {CONTENEDOR_CUERPO} > h2, {CONTENEDOR_CUERPO} > h3"):
            t = "".join(p.xpath(".//text()").getall()).strip()
            if t:
                parrafos.append(t)
        return "\n".join(parrafos)

    def _etiquetas(self, response, ld):
        tags = response.css('meta[property="article:tag"]::attr(content)').getall()
        if not tags:
            kw = ld.get("keywords")
            if isinstance(kw, str):
                tags = [k.strip() for k in kw.split(",")]
            elif isinstance(kw, list):
                tags = kw
        return [t for t in tags if t]

    def _autor(self, ld):
        autor = ld.get("author")
        if isinstance(autor, list):
            autor = autor[0] if autor else None
        if isinstance(autor, dict):
            return autor.get("name")   # en Hipertextual suele venir solo @id -> None
        return autor if isinstance(autor, str) else None

    def _primero(self, valor):
        if isinstance(valor, list):
            return valor[0] if valor else None
        return valor

    def _limpiar(self, texto):
        if not texto:
            return texto
        return " ".join(html.unescape(html.unescape(texto)).split())