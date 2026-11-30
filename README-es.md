# Ayuda para el precio de Airbnb en Madrid

[English](README.md) | **Español** | [Deutsch](README-de.md)

![CI](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml/badge.svg)

**Pregunta:** soy anfitrión por primera vez con un estudio pequeño o un apartamento de un dormitorio para hasta 2 huéspedes en el centro de Madrid (a unos 20 minutos a pie de la Puerta del Sol). ¿Qué precio por noche debería cobrar para competir con los anuncios bien valorados?

Un proyecto de aprendizaje automático que sugiere un precio por noche basado en datos (con un rango habitual) para que los anfitriones nuevos no pongan un precio demasiado alto ni demasiado bajo. Incluye una demo en Streamlit en español, inglés y alemán.

*Un proyecto independiente, sin afiliación, respaldo ni patrocinio de Airbnb ni de Inside Airbnb (véase [DATA_NOTICE.md](DATA_NOTICE.md), en inglés).*

## Resultados

Entrenado con unos 970 apartamentos pequeños activos y bien valorados (4+ estrellas); evaluado una sola vez con 242 anuncios no vistos.

| | MAE por noche en test |
|---|---|
| Modelo final (LightGBM) | **33,2 EUR** (IC 95 % 30,0-36,8) |
| Referencia (mediana de precio del barrio) | 36,2 EUR (IC 95 % 32,8-40,1) |

- El modelo mejora a la referencia en unos **3,0 EUR (8,4 %)** (Wilcoxon pareado p = 0,008); el R2 ronda 0,13.
- Seis modelos (Ridge, KNN, Random Forest, Gradient Boosting, XGBoost, LightGBM) están estadísticamente empatados; LightGBM se eligió por validación cruzada antes de mirar el conjunto de test.
- Un lavavajillas y un ascensor son las señales más fuertes (probablemente indicadores de la calidad del edificio, no causas).
- El rango del 80 % es amplio (unos 118 EUR): hay que leer el resultado como una zona razonable, no como un precio exacto.

## Limitaciones

- Solo el centro de Madrid (a unos 1,3 km de la Puerta del Sol); otras ciudades y distritos periféricos quedan para más adelante. La demo se niega a dar un precio fuera de los seis barrios cubiertos.
- Unas 970 filas de entrenamiento, una sola captura de septiembre de 2026, precios cotizados (no realizados), sin fotos ni texto de reseñas.
- Las reseñas y valoraciones se usan para seleccionar los anuncios de entrenamiento y en el análisis exploratorio, nunca como variables del modelo (un anfitrión nuevo no tiene ninguna).

## Datos

Fuente: [Inside Airbnb](https://insideairbnb.com/get-the-data/), Madrid, captura del 17 de septiembre de 2026. Licencia: Creative Commons Atribución 4.0 (CC BY 4.0); cita a Inside Airbnb como fuente, con la ubicación y la fecha de recogida. Los datos no deben republicarse, por eso no se guardan en este repositorio. Las condiciones de uso están en [DATA_NOTICE.md](DATA_NOTICE.md) (en inglés).

Los datos no se guardan en este repositorio. Descarga estos archivos y colócalos en `data/raw/`:
- `listings.csv.gz` (anuncios detallados)
- `reviews.csv.gz` (reseñas detalladas)
- `neighbourhoods.geojson`
- `calendar.csv.gz` (opcional, no se usa)

Coordenadas de las estaciones de metro: colaboradores de OpenStreetMap (ODbL), descargadas con la API Overpass en `data/raw/metro-stations/stations.json`:

```
mkdir -p data/raw/metro-stations
curl -A "ml-study-project" -o data/raw/metro-stations/stations.json \
  --data-urlencode 'data=[out:json][timeout:60];(node["station"="subway"](40.30,-3.85,40.55,-3.55););out;' \
  https://overpass-api.de/api/interpreter
```

## Instalación

Python 3.12.

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

Desde la raíz del repositorio:

```
python -m src.data_processing   # data/raw -> data/processed
python -m src.training          # entrena los modelos, escribe data/train, data/test y models/
python -m src.evaluation        # evalúa los modelos con data/test
streamlit run app-streamlit/app.py
```

Los modelos entrenados ya están en `models/`, así que la app funciona sin reentrenar (solo necesita `models/`, no `data/`).

## Pruebas

```
pip install -r requirements-dev.txt
ruff check .
bandit -q -r src app-streamlit scripts -ll
pytest --cov=src
```

O todo de una vez: `make check` (`make help` lista todos los objetivos: `data`, `train`, `evaluate`, `app`, `test`, `lint`, `security`, `privacy`, `changelog`).

Las pruebas usan datos sintéticos pequeños (los datos reales no están en el repositorio) y cubren el procesamiento de datos, la referencia, las funciones de entrenamiento, la evaluación, los ejemplos de la documentación y la app en los tres idiomas. La cobertura la muestra `pytest --cov=src` y el registro del CI. No se cubren los puntos de entrada de línea de comandos ni la búsqueda completa de hiperparámetros. Las mismas comprobaciones se ejecutan en GitHub Actions con cada push (`.github/workflows/ci.yml`).

## Estructura

- `data/`: `raw`, `processed`, `train`, `test` (contenido ignorado por git)
- `notebooks/`: `01-data-sources`, `02-cleaning-eda`, `03-training-evaluation`
- `src/`: `data_processing.py`, `training.py`, `evaluation.py`, `baseline.py`
- `tests/`: pruebas automáticas (pytest)
- `MODEL_CARD.md`: qué hace el modelo, su uso previsto, resultados por grupos y sus límites (en inglés)
- `scripts/`: scripts auxiliares (generador del changelog)
- `models/`: `trained-model-<n>.pkl`, `final-model.pkl`, resultados de validación cruzada y de test
- `app-streamlit/`: la app de demostración y su `requirements.txt`
- `docs/`: una presentación (negocio y técnica) en español, inglés y alemán (`presentation-<idioma>.pptx`) y un informe de negocio ([English](docs/report-en.md), [Español](docs/report-es.md), [Deutsch](docs/report-de.md))
- `site/`: sitio de una página en español, inglés y alemán con todo el proyecto (`python site/build.py` lo regenera; abre `site/index.html`)
- `docs/tech-stack.md`: las herramientas y bibliotecas usadas (en inglés)

## Cita

Véase `CITATION.cff` (GitHub muestra un botón "Cite this repository"). Cita también el conjunto de datos de Inside Airbnb; el modelo se describe en [MODEL_CARD.md](MODEL_CARD.md) (en inglés); las fuentes y las condiciones de uso están en [DATA_NOTICE.md](DATA_NOTICE.md) (en inglés). El registro de cambios está en [CHANGELOG.md](CHANGELOG.md).

## Licencia

El código se publica bajo la licencia MIT (véase `LICENSE`). Los documentos (READMEs, informes, presentaciones, figuras) se publican bajo CC BY 4.0 (véase `LICENSE-DOCS.md`). Los datos no forman parte de este repositorio y conservan su propia licencia (véase Datos y `DATA_NOTICE.md`).
