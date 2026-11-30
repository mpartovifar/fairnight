# Madrid Airbnb Price Helper

**English** | [Español](README-es.md) | [Deutsch](README-de.md)

![CI](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml/badge.svg)

**Question:** I'm a first-time host with a small studio or one-bedroom apartment for up to 2 guests in central Madrid (within about a 20-minute walk of Puerta del Sol). What nightly price should I charge to compete with well-rated listings?

A machine learning project that suggests a data-driven nightly price (with a typical range) so new hosts don't overprice or underprice their listing. It includes a Streamlit demo in English, Spanish and German.

*An independent project, not affiliated with, endorsed by or sponsored by Airbnb or Inside Airbnb (see [DATA_NOTICE.md](DATA_NOTICE.md)).*

## Results

Trained on about 970 active, well-rated (4+ stars) small apartments; evaluated once on 242 unseen listings.

| | Test MAE per night |
|---|---|
| Final model (LightGBM) | **33.2 EUR** (95% CI 30.0-36.8) |
| Baseline (median price of the neighbourhood) | 36.2 EUR (95% CI 32.8-40.1) |

- The model is about **3.0 EUR (8.4%) better** than the baseline (paired Wilcoxon p = 0.008); R2 is about 0.13.
- Six models (Ridge, KNN, Random Forest, Gradient Boosting, XGBoost, LightGBM) are statistically tied; LightGBM was chosen by cross-validation before looking at the test set.
- A dishwasher and an elevator are the strongest signals (probably proxies for building quality, not causes).
- The 80% range is wide (about 118 EUR): treat the output as a reasonable region, not an exact price.

## Limitations

- Central Madrid only (about 1.3 km from Puerta del Sol); other cities and outer districts are for later. The demo refuses to give a price outside the six covered neighbourhoods.
- About 970 training rows, one September 2026 snapshot, quoted (not realised) prices, no photos or review text.
- Reviews and ratings are used to select training listings and in the exploratory analysis, never as model features (a new host has none).

## Data

Source: [Inside Airbnb](https://insideairbnb.com/get-the-data/), Madrid, snapshot of 17 September 2026. Licence: Creative Commons Attribution 4.0 (CC BY 4.0); please credit Inside Airbnb as the source, with the location and collection date. The data must not be republished, so it is not stored in this repo. See [DATA_NOTICE.md](DATA_NOTICE.md) for the terms of use.

Data is not stored in this repo. Download these files and put them in `data/raw/`:
- `listings.csv.gz` (detailed listings)
- `reviews.csv.gz` (detailed reviews)
- `neighbourhoods.geojson`
- `calendar.csv.gz` (optional, not used)

Metro station coordinates: OpenStreetMap contributors (ODbL), downloaded with the Overpass API into `data/raw/metro-stations/stations.json`:

```
mkdir -p data/raw/metro-stations
curl -A "ml-study-project" -o data/raw/metro-stations/stations.json \
  --data-urlencode 'data=[out:json][timeout:60];(node["station"="subway"](40.30,-3.85,40.55,-3.55););out;' \
  https://overpass-api.de/api/interpreter
```

## Setup

Python 3.12.

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

From the repo root:

```
python -m src.data_processing   # data/raw -> data/processed
python -m src.training          # trains the models, writes data/train, data/test and models/
python -m src.evaluation        # scores the models on data/test
streamlit run app-streamlit/app.py
```

The trained models are already in `models/`, so the app runs without retraining (it needs only `models/`, not `data/`).

## Testing

```
pip install -r requirements-dev.txt
ruff check .
bandit -q -r src app-streamlit scripts -ll
pytest --cov=src
```

Or in one go: `make check` (run `make help` to list all targets: `data`, `train`, `evaluate`, `app`, `test`, `lint`, `security`, `privacy`, `changelog`).

The tests use small synthetic data (the real data is not in the repo) and cover data processing, the baseline, the training helpers, evaluation, the documentation examples and the app in all three languages. Coverage is printed by `pytest --cov=src` and in the CI log. The command-line entry points and the full grid search are not covered. The same checks run on GitHub Actions on every push (`.github/workflows/ci.yml`).

## Structure

- `data/`: `raw`, `processed`, `train`, `test` (contents gitignored)
- `notebooks/`: `01-data-sources`, `02-cleaning-eda`, `03-training-evaluation`
- `src/`: `data_processing.py`, `training.py`, `evaluation.py`, `baseline.py`
- `tests/`: automated tests (pytest)
- `MODEL_CARD.md`: what the model does, its intended use, results by group and its limits
- `scripts/`: helper scripts (changelog generator)
- `models/`: `trained-model-<n>.pkl`, `final-model.pkl`, cross-validation and test results
- `app-streamlit/`: the demo app and its `requirements.txt`
- `docs/`: one presentation (business and technical) in English, Spanish and German (`presentation-<lang>.pptx`) and a business report ([English](docs/report-en.md), [Español](docs/report-es.md), [Deutsch](docs/report-de.md))
- `site/`: one-page site in English, Spanish and German with the whole project (`python site/build.py` regenerates it; open `site/index.html`)
- `docs/tech-stack.md`: the tools and libraries used

## Citation

See `CITATION.cff` (GitHub shows a "Cite this repository" button). Please also cite the Inside Airbnb dataset; the model is described in [MODEL_CARD.md](MODEL_CARD.md); the sources and terms of use are in [DATA_NOTICE.md](DATA_NOTICE.md). The changelog is in [CHANGELOG.md](CHANGELOG.md).

## Licence

The code is released under the MIT licence (see `LICENSE`). The documents (READMEs, reports, decks, figures) are released under CC BY 4.0 (see `LICENSE-DOCS.md`). The data is not part of this repository and keeps its own licence (see Data and `DATA_NOTICE.md`).
