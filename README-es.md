# Ayuda para el precio de Airbnb en Madrid

[English](readme_detailed.md) | **Español** | [Deutsch](README-de.md)

[![CI](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml/badge.svg)](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml)
[![Pages](https://github.com/mpartovifar/fairnight/actions/workflows/pages.yml/badge.svg)](https://mpartovifar.github.io/fairnight/)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Licencia del código](https://img.shields.io/badge/c%C3%B3digo-MIT-green)
![Licencia de los documentos](https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey)

Un proyecto de aprendizaje automático que sugiere un precio por noche, con un rango habitual, para un apartamento pequeño del centro de Madrid.

| | |
|---|---|
| **Sitio del proyecto** | <https://mpartovifar.github.io/fairnight/es/index.html> (español, inglés, alemán) |
| **Demo en directo** | <https://fairnight-6v5dm3nmbp2qjruylb5xrb.streamlit.app/> |
| **Presentación** | [Español](docs/presentation-es.pptx) · [English](docs/presentation-en.pptx) · [Deutsch](docs/presentation-de.pptx) |
| **Ficha del modelo** | [MODEL_CARD.md](MODEL_CARD.md) (en inglés) |

*Un proyecto independiente, sin afiliación, respaldo ni patrocinio de Airbnb ni de Inside Airbnb (véase [DATA_NOTICE.md](DATA_NOTICE.md), en inglés).*

## Resumen

**Pregunta.** Un anfitrión nuevo tiene un estudio pequeño o un apartamento de un dormitorio para hasta 2 huéspedes en el centro de Madrid, a unos 20 minutos a pie de la Puerta del Sol. ¿Qué precio por noche debería cobrar para competir con los anuncios bien valorados?

**Enfoque.** Se filtran los anuncios públicos de Inside Airbnb (Madrid, 17 de septiembre de 2026) a este caso, y quedan 1.209 anuncios: 967 para entrenar y 242 reservados para una única prueba final. Se comparan seis modelos de regresión y una referencia con búsqueda de parámetros y validación cruzada. El modelo final es LightGBM, elegido por validación cruzada antes de usar el conjunto de test.

**Hallazgo.** El modelo mejora a la referencia (la mediana de precio del barrio) de forma modesta pero real. Su resultado es una zona razonable, no un precio exacto.

## Resultados principales

Evaluado una sola vez con 242 anuncios que no se usaron para entrenar ni para elegir el modelo. El error es el error absoluto medio (MAE) en EUR por noche; menor es mejor.

| | MAE por noche en test |
|---|---|
| Modelo final (LightGBM) | **33,2 EUR** (IC 95 % 30,0-36,8) |
| Referencia (mediana de precio del barrio) | 36,2 EUR (IC 95 % 32,8-40,1) |

- El modelo mejora a la referencia en unos **3,0 EUR (8,4 %)** (Wilcoxon pareado p = 0,008); el R² ronda 0,13.
- Seis modelos (Ridge, KNN, Random Forest, Gradient Boosting, XGBoost, LightGBM) no se distinguen con claridad; sus intervalos de validación cruzada se solapan (una comprobación aproximada, no una prueba formal de igualdad). XGBoost tiene el menor error en test (32,7 EUR), pero LightGBM se eligió antes por validación cruzada.
- Un lavavajillas y un ascensor son las señales más fuertes (importancia por permutación). Probablemente representan la calidad del edificio; son asociaciones, no causas.
- El rango habitual del 80 % tiene unos 118 EUR de ancho de media (110 EUR en el tercio más bajo de precios predichos, 126 EUR en el más alto) y cubrió el 85 % de los anuncios de test.

## Datos

| | |
|---|---|
| Fuente | [Inside Airbnb](https://insideairbnb.com/get-the-data/), Madrid, captura fechada el 17 de septiembre de 2026 (valores `last_scraped` del archivo: del 19 al 22 de septiembre de 2026) |
| Licencia | Creative Commons Atribución 4.0 (CC BY 4.0) |
| Tamaño | 23.109 anuncios, filtrados a 1.209 (967 entrenamiento, 242 test) |
| Selección | Viviendas enteras para hasta 2 huéspedes y como máximo 1 dormitorio, activas en el último año, con 4 estrellas o más, a menos de 1,3 km de la Puerta del Sol |
| Variables | 19: barrio, valoración de la zona, tamaño, noches mínimas, tipo de propiedad, 10 servicios |
| No se usan como variables | Reseñas, historial del anfitrión, coordenadas exactas, fotos, texto |

Los datos no deben republicarse, por eso **no se guardan en este repositorio**. Descarga estos archivos de Inside Airbnb y colócalos en `data/raw/`:

- [`listings.csv.gz`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/data/listings.csv.gz) (anuncios detallados)
- [`reviews.csv.gz`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/data/reviews.csv.gz) (reseñas detalladas)
- [`neighbourhoods.geojson`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/visualisations/neighbourhoods.geojson)
- [`calendar.csv.gz`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/data/calendar.csv.gz) (opcional, no se usa)

**Embudo de filtros.** `python -m src.data_processing` imprime estos recuentos (también el notebook 02); compáralos con tu descarga. Condiciones de uso: [políticas de datos de Inside Airbnb](https://insideairbnb.com/data-policies/).

| Paso | Anuncios |
|---|---:|
| Anuncios en Madrid (sin filtrar) | 23.109 |
| Viviendas enteras | 16.182 |
| Hasta 2 huéspedes y como máximo 1 dormitorio | 4.716 |
| Con precio | 3.864 |
| Precio cotizado para una estancia de hasta 14 noches | 2.879 |
| Precio entre 20 y 300 EUR | 2.674 |
| Tras eliminar ids duplicados | 2.674 |
| Al menos 1 reseña en el último año | 2.437 |
| Valoración de 4,0 o más | 2.368 |
| A menos de 1,3 km de la Puerta del Sol (final) | 1.209 |

Para la comprobación temporal (`python -m src.temporal`, opcional) descarga también la captura anterior, [`listings.csv.gz` del 2026-06-20](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-06-20/data/listings.csv.gz), en `data/raw/snapshots/2026-06-20/`. Existe una captura del 2025-12-14, pero su columna de precio está vacía y no se puede usar. Los experimentos de `experiments/` (opcionales) usan además la captura del [2026-03-24](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-03-24/data/listings.csv.gz), en `data/raw/snapshots/2026-03-24/`.

Las coordenadas de las estaciones de metro vienen de los colaboradores de OpenStreetMap (ODbL), descargadas con la API Overpass:

```
mkdir -p data/raw/metro-stations
curl -A "ml-study-project" -o data/raw/metro-stations/stations.json \
  --data-urlencode 'data=[out:json][timeout:60];(node["station"="subway"](40.30,-3.85,40.55,-3.55););out;' \
  https://overpass-api.de/api/interpreter
```

Cita a Inside Airbnb como fuente, con la ubicación y la fecha de recogida. Condiciones de uso: [DATA_NOTICE.md](DATA_NOTICE.md) (en inglés).

## Método

1. **Dividir primero:** 80 % entrenamiento, 20 % test (semilla 42). El test se usa una sola vez, al final.
2. **Pipeline:** la imputación, el escalado y la codificación ocurren dentro de cada pliegue de validación cruzada, así que no hay fuga de información.
3. **Modelos:** Ridge, KNN, Random Forest, Gradient Boosting, XGBoost y LightGBM, cada uno con `GridSearchCV` (5 pliegues, puntuado con MAE), más una referencia que predice la mediana del barrio. KMeans es la parte no supervisada (k = 2, silueta 0,19: segmentos débiles).
4. **Evaluación:** MAE, RMSE y R² en el test reservado, intervalos de confianza por bootstrap, una prueba de Wilcoxon pareada frente a la referencia, resultados por grupo e importancia por permutación.

Los detalles y todas las figuras están en los notebooks y en la [ficha del modelo](MODEL_CARD.md) (en inglés).

## Reproducir

Python 3.12. Las versiones de las dependencias están fijadas en `requirements.txt`.

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Con los datos en `data/raw/` (véase Datos), desde la raíz del repositorio:

```
python -m src.data_processing   # data/raw -> data/processed
python -m src.training          # entrena los modelos, escribe data/train, data/test y models/
python -m src.evaluation        # puntúa los modelos con data/test
python -m src.spatial           # comprobación dejando fuera un barrio cada vez
python -m src.temporal          # comprobación con modelo congelado y hacia delante en el tiempo (necesita la captura anterior)
streamlit run app-streamlit/app.py
```

Los modelos entrenados ya están en `models/`, así que la demo funciona sin reentrenar. Solo necesita `models/`, no `data/`. Ejecuta `make help` para ver todos los atajos.

### Pruebas

```
pip install -r requirements-dev.txt
make check          # ruff, bandit, comprobación de privacidad y pytest con cobertura
```

Las pruebas usan datos sintéticos pequeños (los datos reales no están en el repositorio) y cubren el procesamiento de datos, la referencia, las funciones de entrenamiento, la evaluación, los ejemplos de la documentación y la app en los tres idiomas. Una prueba de extremo a extremo ejecuta el procesamiento, el entrenamiento y la evaluación con datos sintéticos, con un ajuste por modelo en lugar de la rejilla completa, y comprueba que una segunda ejecución da la misma división, los mismos modelos y el mismo rango. Los datos se comprueban con un esquema (`src/validation.py`) antes de guardarlos y antes de entrenar. Los archivos de los modelos llevan sumas SHA-256 (`models/SHA256SUMS`) que la demo y una prueba de CI verifican. La búsqueda completa de parámetros y los propios scripts de línea de comandos no se ejecutan en CI. Las mismas comprobaciones se ejecutan en GitHub Actions en cada push.

Cada entrenamiento escribe `models/run-metadata.json`: la captura de datos y su huella (SHA-256), la revisión del código, las versiones de los paquetes, la división, la regla de selección y, tras `python -m src.evaluation`, las métricas de test. Los modelos incluidos aquí se entrenaron antes de que existiera este registro, así que el archivo aparece con el siguiente entrenamiento.

## Estructura del repositorio

```
data/            raw, processed, train, test (el contenido está en .gitignore)
notebooks/       01-data-sources, 02-cleaning-eda, 03-training-evaluation
src/             data_processing.py, training.py, evaluation.py, spatial.py, temporal.py, validation.py, artifacts.py, baseline.py, runinfo.py
models/          trained-model-<n>.pkl, final-model.pkl, resultados de validación cruzada y de test
app-streamlit/   la app de demostración y su requirements.txt
tests/           pruebas automáticas (pytest)
scripts/         scripts auxiliares (generador del changelog, comprobación de privacidad)
docs/            presentación (en, es, de), informe, notas de preguntas y respuestas, tech stack
site/            sitio de una página del proyecto (python site/build.py lo regenera)
.github/         CI y el workflow de GitHub Pages
```

## Limitaciones y ética

- Solo el centro de Madrid (a unos 1,3 km de la Puerta del Sol). La demo no da precio fuera de los seis barrios cubiertos.
- Unas 970 filas de entrenamiento, una sola captura de septiembre de 2026, precios cotizados (no realizados), sin fotos ni texto de reseñas.
- Se sobreestiman los anuncios baratos y se subestiman los caros; el modelo es más débil para apartamentos premium.
- Las reseñas y valoraciones seleccionan los anuncios de entrenamiento, pero nunca son variables del modelo, porque un anfitrión nuevo no tiene ninguna.
- No se usan datos personales. A propósito no se valoraron los barrios según quién vive en ellos.
- **Barrios no vistos (solo el centro):** dejando fuera un barrio cada vez, el error es unos 2,4 EUR mayor que con una división aleatoria (39,2 frente a 36,7 EUR), y aún 1,1 EUR menor que una referencia que ignora la ubicación. Véase la [ficha del modelo](MODEL_CARD.md) (en inglés).
- **A lo largo del tiempo (una captura anterior, junio de 2026):** el nivel de precios se movió unos 30 EUR en tres meses, el error fue de 42 a 50 EUR entre capturas frente a 32 a 37 EUR dentro de una, y el modelo no tuvo una ventaja constante sobre la mediana del barrio. El rango habitual cubrió del 57 al 73 % en lugar del 80 %. Hay que reentrenar con datos recientes para cada captura o temporada. Véase la [ficha del modelo](MODEL_CARD.md) (en inglés). Reescalar con un índice de mercado de cada captura (la mediana de los precios cotizados de todas las viviendas enteras pequeñas del archivo) elimina el sesgo de nivel: el error medio baja de unos 30 EUR a como mucho 3 EUR, el error a 36 a 40 EUR y la cobertura del rango sube al 67 a 84 %; pero entonces el modelo no mejora la mediana del barrio en los anuncios de junio y solo mejora 1,0 EUR en los anuncios nuevos de septiembre (no significativo).
- **Más datos y un ajuste del nivel de precios (exploratorio):** añadir capturas anteriores al entrenamiento o usar variables de distancia y densidad no ayudó con claridad (32,7 a 33,2 EUR frente a 33,2 EUR). Modelar el nivel de precios elimina el sesgo entre capturas (el error medio baja de hasta 34 EUR a como mucho 5 EUR) y sube la cobertura del rango en seis de siete casos, pero en anuncios totalmente nuevos el modelo supera a una referencia que conoce el nivel solo en 0,4 a 1,2 EUR (1 a 3 %, no significativo). El modelo publicado no cambia. Véase la [ficha del modelo](MODEL_CARD.md) (en inglés).
- **Aún sin probar:** una comparación año contra año y la zona fuera del centro. El test principal es un 20 % aleatorio de una sola captura.
- El rango de la demo depende del precio predicho (unos 110 EUR de ancho en el tercio más bajo, 126 EUR en el más alto; 118 EUR de media). Cubrió el 85 % de los anuncios de test (intervalo del 95 %: 80 a 89 %), el 88 % en el tercio más bajo de precios predichos (79 a 93 %) y el 83 % en el más alto (73 a 89 %). Con la banda fija anterior, el tercio más alto estaba en el 80 %; la diferencia entre ambas no está establecida estadísticamente. El error crece solo débilmente con el precio (correlación 0,09), por lo que la banda no puede ser mucho más estrecha para anuncios modestos. Véase la [ficha del modelo](MODEL_CARD.md) (en inglés).
- **Segmento más amplio (exploratorio):** con un radio de 2 a 3 km, todo Madrid, hasta 4 huéspedes y 2 dormitorios o sin límite de tamaño, la ventaja sobre la mediana del barrio sigue siendo de unos 3 EUR (8 %) en cada radio y sube a 4-6 EUR (10-15 %) cuando se admiten apartamentos más grandes (solo validación cruzada). Véase la [ficha del modelo](MODEL_CARD.md) (en inglés).
- **Índice de comodidades con PCA (exploratorio):** sustituir las diez variables de comodidades por 1 a 3 componentes principales empeora el modelo: error de validación cruzada de 39,0 a 39,6 EUR frente a 37,3 EUR (dispersión entre semillas de 0,2 a 0,4), y de 2 a 3 EUR peor en barrios no vistos. El primer componente es un eje de confort, no el lavavajillas ni el ascensor, que son los que llevan la señal de precio. Véase la [ficha del modelo](MODEL_CARD.md) (en inglés).

El uso previsto, los usos fuera de alcance y los resultados por grupo están en la [ficha del modelo](MODEL_CARD.md) (en inglés).

## Documentación

| | |
|---|---|
| [Sitio del proyecto](https://mpartovifar.github.io/fairnight/es/index.html) | Todo el proyecto en una página |
| [Informe](docs/report-es.md) | Resumen del proyecto ([English](docs/report-en.md), [Deutsch](docs/report-de.md)) |
| [Preguntas y respuestas](docs/qa-es.md) | Respuestas cortas a posibles preguntas ([English](docs/qa-en.md), [Deutsch](docs/qa-de.md)) |
| [Ficha del modelo](MODEL_CARD.md) | Qué hace el modelo, su uso y sus límites (en inglés) |
| [Aviso sobre los datos](DATA_NOTICE.md) | Fuentes, licencias y condiciones de uso (en inglés) |
| [Tech stack](docs/tech-stack.md) | Herramientas y bibliotecas (en inglés) |
| [ML Test Score](docs/ml-test-score.md) | Autoevaluación con la rúbrica de Google, con la evidencia de cada prueba (en inglés) |
| [Changelog](CHANGELOG.md) | Historial de cambios |

## Cómo citar

Véase [CITATION.cff](CITATION.cff); GitHub muestra un botón «Cite this repository». Cita también el conjunto de datos de Inside Airbnb.

```bibtex
@software{partovifar_fairnight_2026,
  author  = {Partovifar, Michael Arman},
  title   = {Madrid Airbnb Price Helper},
  year    = {2026},
  url     = {https://github.com/mpartovifar/fairnight},
  license = {MIT}
}
```

## Licencia

El código se publica bajo la licencia MIT (véase [LICENSE](LICENSE)). Los documentos (READMEs, informes, presentaciones, figuras) se publican bajo CC BY 4.0 (véase [LICENSE-DOCS.md](LICENSE-DOCS.md)). Los datos no forman parte de este repositorio y conservan su propia licencia (véase Datos y [DATA_NOTICE.md](DATA_NOTICE.md)).

## Autor

Michael Arman Partovifar · [GitHub](https://github.com/mpartovifar)
