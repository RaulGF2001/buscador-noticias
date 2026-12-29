# Buscador de noticias de tecnología

Buscador de noticias en español que reúne artículos de varios medios, ordena los resultados por relevancia y puede redactar una respuesta breve que cita sus fuentes. Lo hicimos en 2026 para una práctica de Recuperación de Información del Máster en Ingeniería Informática de la UDC.

![Resultados de una búsqueda](docs/buscador.png)

## Cómo funciona

1. **Rastreo:** dos *spiders* de Scrapy recogen artículos de Xataka e Hipertextual, respetando `robots.txt` y con pausas entre peticiones.
2. **Preparación:** se limpian los textos, se quitan duplicados y se unifican las categorías.
3. **Índice:** Elasticsearch, con análisis para español y sinónimos ("GTA 6" y "GTA VI").
4. **Búsqueda:** da más peso al título y al subtítulo, premia las frases y permite filtrar por medio y categoría.
5. **Respuesta generada (RAG):** un modelo de lenguaje resume los tres primeros resultados y enlaza cada fuente.

## Resultados

Comparamos una búsqueda básica con la nuestra en 10 consultas, sobre 882 artículos y con los resultados juzgados a mano:

| | Básica | Mejorada |
|---|---|---|
| P@5 | 0,62 | **0,64** |
| P@10 | 0,48 | **0,49** |
| MAP@10 | **0,90** | 0,88 |

La calidad de los primeros resultados es parecida. La mejora está en el ruido: "precio iPad mini OLED" pasa de 256 resultados a 19. El detalle está en [la comparación](docs/comparacion.md).

## Probarlo

Necesitas Python 3.13 y Docker.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
python -m pip install -r web/requirements.txt

docker compose up -d --wait
python datos/preparar.py
python indice/reindex.py
python -m flask --app web.app run
```

Abre http://127.0.0.1:5000 y busca, por ejemplo, "coche eléctrico" o "malware en Android".

El repositorio incluye **20 noticias inventadas** para probarlo. No contiene los artículos de los medios, que son de sus autores.

### Con artículos reales

El rastreo completo tarda unos 25 minutos. Antes, copia `.env.example` como `.env` y pon tu correo en `CONTACTO`, para que los medios sepan quién hace las peticiones.

```bash
cd crawler
scrapy crawl xataka -O xataka.jsonl
scrapy crawl hipertextual -O hipertextual.jsonl
cd ..
python datos/preparar.py
python indice/reindex.py
```

Las cifras de la tabla son de los artículos de octubre de 2026. `python indice/comparar.py` repite la evaluación, pero solo tiene sentido con esos mismos artículos.

### Respuesta generada

El botón «Generar respuesta» necesita `IRLAB_API_KEY`, un token del servicio del IRLab de la UDC. Sin él, el buscador funciona igual.

## Estructura

| Carpeta | Contenido |
|---|---|
| `crawler/` | Rastreo con Scrapy |
| `datos/` | Limpieza y muestra ficticia |
| `indice/` | Índice, búsqueda y evaluación |
| `llm/` | Respuesta generada, con caché y control de consumo |
| `web/` | Interfaz con Flask |

## Autores

[Raúl García Ferreiro](https://github.com/RaulGF2001) y [Santiago López Silva](https://github.com/s-lopez5).
