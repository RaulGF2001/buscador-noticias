import hashlib
import html
import json
import re

from scrapy.spiders import SitemapSpider

TIPOS_ARTICULO = {"NewsArticle", "Article", "BlogPosting", "ReportageNewsArticle", "AnalysisNewsArticle"}

# Créditos y enlaces finales del artículo, p. ej. "Imagen de portada | Xataka" o "En Xataka | Otro titular"
RUIDO_FINAL = re.compile(
    r"^(?:En Xataka\b.*|Fotos?|Im[aá]gen(?:es)?(?:\s+\w+){0,2}|Portada|V[ií]a|Fuente|Más información)\s*\|", re.I
)

# Ofertas y sorteos para miembros: no son noticias
SECCIONES_EXCLUIDAS = ("/seleccion/", "/xataka-xtra/")


class XatakaSpider(SitemapSpider):
    name = "xataka"
    allowed_domains = ["xataka.com"]
    custom_settings = {"CLOSESPIDER_ITEMCOUNT": 1000}
    # Sitemaps del robots.txt: noticias recientes primero, luego el archivo.
    # Se descarta club/sitemap.xml (Xataka Club, no son noticias).
    sitemap_urls = [
        "https://www.xataka.com/sitemap_news.xml",
        "https://www.xataka.com/sitemap_index.xml",
    ]
    # Del índice solo el archivo mensual: los sitemaps por categoría son irregulares.
    # Octubre de 2026 tiene unos 950 artículos útiles, dentro del límite de la propuesta.
    sitemap_follow = [r"/archivos/2026/10/"]

    def sitemap_filter(self, entries):
        for entry in entries:
            if not self._excluida(entry.get("loc", "")):
                yield entry

    def parse(self, response):
        if self._excluida(response.url):
            return

        ld = self._articulo_jsonld(response)
        og_type = self._meta(response, "og:type")
        if not ld and og_type != "article":
            return  # no es un artículo (portadas, etiquetas, etc.)
        ld = ld or {}

        url = response.css('link[rel="canonical"]::attr(href)').get() or response.url

        # El HTML separa los bloques "En Xataka" del cuerpo; el JSON-LD los lleva pegados al texto
        texto = self._texto_html(response) or ld.get("articlebody") or ld.get("articleBody")
        if not texto:
            return

        yield {
            "id": hashlib.sha1(url.encode("utf-8")).hexdigest(),
            "titulo": self._limpiar(self._meta(response, "og:title") or ld.get("headline")),
            "subtitulo": self._limpiar(self._meta(response, "og:description") or ld.get("description")),
            "texto": self._limpiar(texto),
            "url": url,
            "sitio": "Xataka",
            "fecha": self._meta(response, "article:published_time") or ld.get("datePublished"),
            "categoria": self._meta(response, "article:section") or self._primero(ld.get("articleSection")),
            "etiquetas": self._etiquetas(response, ld),
            "autor": self._autor(ld) or response.css('meta[name="author"]::attr(content)').get(),
        }

    # ---------- utilidades ----------

    def _excluida(self, url):
        return any(seccion in url for seccion in SECCIONES_EXCLUIDAS)

    def _meta(self, response, prop):
        return response.css(f'meta[property="{prop}"]::attr(content)').get()

    def _articulo_jsonld(self, response):
        """Devuelve el primer objeto JSON-LD de tipo artículo, si existe."""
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
        """Cuerpo del artículo: bloques de texto directos de div.blob, sin créditos finales."""
        parrafos = []
        for bloque in response.css(
            "div.blob > p, div.blob > blockquote, div.blob > h2, div.blob > h3, "
            "div.blob > ul > li, div.blob > ol > li"
        ):
            t = "".join(bloque.xpath(".//text()").getall()).strip()
            if t and not RUIDO_FINAL.match(t):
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
            return autor.get("name")
        return autor if isinstance(autor, str) else None

    def _primero(self, valor):
        if isinstance(valor, list):
            return valor[0] if valor else None
        return valor

    def _limpiar(self, texto):
        if not texto:
            return texto
        # Doble unescape: Xataka publica entidades escapadas dos veces (&amp;nbsp;)
        return " ".join(html.unescape(html.unescape(texto)).split())
