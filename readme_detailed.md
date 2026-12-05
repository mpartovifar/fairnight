# Madrid Airbnb Price Helper

**English** (detailed) | [Español](README-es.md) | [Deutsch](README-de.md)

This is the full README. The short version for a quick read is [README.md](README.md).

[![CI](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml/badge.svg)](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml)
[![Pages](https://github.com/mpartovifar/fairnight/actions/workflows/pages.yml/badge.svg)](https://mpartovifar.github.io/fairnight/)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Code licence](https://img.shields.io/badge/code-MIT-green)
![Docs licence](https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey)

A machine learning project that suggests a nightly price, with a typical range, for a small apartment in central Madrid.

| | |
|---|---|
| **Project site** | <https://mpartovifar.github.io/fairnight/> (English, Spanish, German) |
| **Live demo** | <https://fairnight-6v5dm3nmbp2qjruylb5xrb.streamlit.app/> |
| **Presentation** | [English](docs/presentation-en.pptx) · [Español](docs/presentation-es.pptx) · [Deutsch](docs/presentation-de.pptx) |
| **Model card** | [MODEL_CARD.md](MODEL_CARD.md) |

*An independent project, not affiliated with, endorsed by or sponsored by Airbnb or Inside Airbnb (see [DATA_NOTICE.md](DATA_NOTICE.md)).*

## Summary

**Question.** A first-time host has a small studio or one-bedroom apartment for up to 2 guests in central Madrid, within about a 20-minute walk of Puerta del Sol. What nightly price should they charge to compete with well-rated listings?

**Approach.** Public listings from Inside Airbnb (Madrid, 17 September 2026) are filtered to this case, leaving 1,209 listings: 967 to train and 242 held out for a single final test. Six regression models and a baseline are compared with cross-validated grid search. The final model is LightGBM, chosen by cross-validation before the test set was used.

**Finding.** The model is a modest but real improvement over the baseline (the median price of the neighbourhood). Its output is a reasonable region, not an exact price.

## Key results

Evaluated once on 242 listings not used for training or model choice. Error is the mean absolute error (MAE) in EUR per night; lower is better.

| | Test MAE per night |
|---|---|
| Final model (LightGBM) | **33.2 EUR** (95% CI 30.0-36.8) |
| Baseline (median price of the neighbourhood) | 36.2 EUR (95% CI 32.8-40.1) |

- The model is about **3.0 EUR (8.4%) better** than the baseline (paired Wilcoxon p = 0.008); R² is about 0.13.
- Six models (Ridge, KNN, Random Forest, Gradient Boosting, XGBoost, LightGBM) are not clearly different; their cross-validation intervals overlap (a rough check, not a formal test of equality). XGBoost has the lowest test error (32.7 EUR), but LightGBM was chosen beforehand by cross-validation.
- A dishwasher and an elevator are the strongest signals (permutation importance). They probably stand in for building quality; they are associations, not causes.
- The typical 80% range is about 118 EUR wide on average (110 EUR in the lowest third of predicted prices, 126 EUR in the highest) and covered 85% of the test listings.

## Data

| | |
|---|---|
| Source | [Inside Airbnb](https://insideairbnb.com/get-the-data/), Madrid, snapshot dated 17 September 2026 (`last_scraped` values in the file: 19 to 22 September 2026) |
| Licence | Creative Commons Attribution 4.0 (CC BY 4.0) |
| Size | 23,109 listings, filtered to 1,209 (967 train, 242 test) |
| Selection | Entire homes for up to 2 guests and at most 1 bedroom, active in the last year, rated 4 stars or more, within 1.3 km of Puerta del Sol |
| Features | 19: neighbourhood, area rating, size, minimum nights, property type, 10 amenities |
| Not used as features | Reviews, host history, exact coordinates, photos, text |

The data must not be republished, so it is **not stored in this repository**. Download these files from Inside Airbnb and put them in `data/raw/`:

- [`listings.csv.gz`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/data/listings.csv.gz) (detailed listings)
- [`reviews.csv.gz`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/data/reviews.csv.gz) (detailed reviews)
- [`neighbourhoods.geojson`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/visualisations/neighbourhoods.geojson)
- [`calendar.csv.gz`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/data/calendar.csv.gz) (optional, not used)

**Filter funnel.** `python -m src.data_processing` prints these counts (so does notebook 02); compare them with your download. Terms of use: [Inside Airbnb data policies](https://insideairbnb.com/data-policies/).

| Step | Listings |
|---|---:|
| Listings in Madrid (raw) | 23,109 |
| Entire homes | 16,182 |
| Up to 2 guests and at most 1 bedroom | 4,716 |
| With a price | 3,864 |
| Price quoted for a stay of up to 14 nights | 2,879 |
| Price between 20 and 300 EUR | 2,674 |
| After removing duplicate ids | 2,674 |
| At least 1 review in the last year | 2,437 |
| Guest rating 4.0 or higher | 2,368 |
| Within 1.3 km of Puerta del Sol (final) | 1,209 |

For the time check (`python -m src.temporal`, optional) also download the earlier snapshot [`listings.csv.gz` of 2026-06-20](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-06-20/data/listings.csv.gz) into `data/raw/snapshots/2026-06-20/`. A snapshot of 2025-12-14 exists but its price column is empty, so it cannot be used. The experiments in `experiments/` (optional) also use the snapshot of [2026-03-24](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-03-24/data/listings.csv.gz), saved in `data/raw/snapshots/2026-03-24/`.

Metro station coordinates come from OpenStreetMap contributors (ODbL), downloaded with the Overpass API:

```
mkdir -p data/raw/metro-stations
curl -A "ml-study-project" -o data/raw/metro-stations/stations.json \
  --data-urlencode 'data=[out:json][timeout:60];(node["station"="subway"](40.30,-3.85,40.55,-3.55););out;' \
  https://overpass-api.de/api/interpreter
```

Credit Inside Airbnb as the source, with the location and collection date. Terms of use: [DATA_NOTICE.md](DATA_NOTICE.md).

## Method

1. **Split first:** 80% train, 20% test (seed 42). The test set is used once, at the end.
2. **Pipeline:** imputation, scaling and encoding run inside each cross-validation fold, so nothing leaks.
3. **Models:** Ridge, KNN, Random Forest, Gradient Boosting, XGBoost and LightGBM, each with `GridSearchCV` (5 folds, scored by MAE), plus a baseline that predicts the neighbourhood median. KMeans serves as the unsupervised part (k = 2, silhouette 0.19: weak segments).
4. **Evaluation:** MAE, RMSE and R² on the held-out test set, bootstrap confidence intervals, a paired Wilcoxon test against the baseline, results by group, and permutation importance.

Details and all figures are in the notebooks and in the [model card](MODEL_CARD.md).

## Reproduce

Python 3.12. Dependency versions are pinned in `requirements.txt`.

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

With the data in `data/raw/` (see Data), from the repository root:

```
python -m src.data_processing   # data/raw -> data/processed
python -m src.training          # trains the models, writes data/train, data/test and models/
python -m src.evaluation        # scores the models on data/test
python -m src.spatial           # leave-one-neighbourhood-out check
python -m src.temporal          # frozen-model and forward-in-time check (needs the earlier snapshot)
streamlit run app-streamlit/app.py
```

The trained models are already in `models/`, so the demo runs without retraining. It needs only `models/`, not `data/`. Run `make help` to list all shortcuts.

### Tests

```
pip install -r requirements-dev.txt
make check          # ruff, bandit, privacy check and pytest with coverage
```

The tests use small synthetic data (the real data is not in the repository) and cover data processing, the baseline, the training helpers, evaluation, the documentation examples and the app in all three languages. An end-to-end test runs data processing, training and evaluation on synthetic data, with one setting per model instead of the full grid, and checks that a second run gives the same split, models and range. The data is checked against a schema (`src/validation.py`) before it is saved and before training. The model files carry SHA-256 checksums (`models/SHA256SUMS`) that the demo and a CI test verify. The full grid search and the command-line wrappers themselves are not run in CI. The same checks run on GitHub Actions on every push.

Every training run writes `models/run-metadata.json`: the data snapshot and fingerprint (SHA-256), the code revision, package versions, the split, the selection rule and, after `python -m src.evaluation`, the test metrics. The models committed here were trained before this record existed, so the file appears with the next training run.

## Repository structure

```
data/            raw, processed, train, test (contents are gitignored)
notebooks/       01-data-sources, 02-cleaning-eda, 03-training-evaluation
src/             data_processing.py, training.py, evaluation.py, spatial.py, temporal.py, validation.py, artifacts.py, baseline.py, runinfo.py
models/          trained-model-<n>.pkl, final-model.pkl, cross-validation and test results
app-streamlit/   the demo app and its requirements.txt
examples/        flask-api and fastapi-api (Dockerfile, monitor.py): APIs around the model (see docs/DEPLOYMENT_GUIDES.md)
tests/           automated tests (pytest)
scripts/         helper scripts (changelog generator, privacy check)
docs/            presentation (en, es, de), report, Q&A notes, tech stack
site/            one-page project site (python site/build.py regenerates it)
.github/         CI and the GitHub Pages workflow
```

## Limitations and ethics

- Central Madrid only (about 1.3 km from Puerta del Sol). The demo gives no price outside the six covered neighbourhoods.
- About 970 training rows, one September 2026 snapshot, quoted (not realised) prices, no photos or review text.
- Cheap listings are overestimated and expensive ones underestimated; the model is weaker for premium apartments.
- Reviews and ratings select the training listings but are never model features, because a new host has none.
- No personal data is used. Neighbourhoods were deliberately not rated by who lives there.
- **Unseen neighbourhoods (centre only):** with one neighbourhood held out at a time, the error is about 2.4 EUR higher than with a random split (39.2 against 36.7 EUR), and still 1.1 EUR below a baseline that ignores location. See the [model card](MODEL_CARD.md).
- **Over time (one earlier snapshot, June 2026):** the price level moved by about 30 EUR in three months, the error was 42 to 50 EUR across snapshots against 32 to 37 EUR inside one, and the model had no consistent advantage over the neighbourhood median. The typical range covered 57 to 73% instead of 80%. Retrain on fresh data for each snapshot or season. See the [model card](MODEL_CARD.md). Rescaling by a market index of each snapshot (the median quoted price of all small entire homes in the file) removes the level bias: the mean error falls from about 30 EUR to within 3 EUR, the error to 36 to 40 EUR and the range coverage to 67 to 84%, but the model is then no better than the neighbourhood median on June listings, and only 1.0 EUR better on new September listings (not significant).
- **More data and a price-level adjustment (exploratory):** adding the earlier snapshots to the training data, or distance and density features, did not clearly help (32.7 to 33.2 EUR against 33.2 EUR). Modelling the price level removes the bias across snapshots (the mean error falls from as much as 34 EUR to within 5 EUR) and raises the range coverage in six of seven cases, but on brand-new listings the model beats a level-aware baseline by only 0.4 to 1.2 EUR (1 to 3%, not significant). The released model is unchanged. See the [model card](MODEL_CARD.md).
- **Not tested yet:** a year-on-year comparison and the area outside the centre. The main test set is a random 20% of one snapshot.
- The demo range depends on the predicted price (about 110 EUR wide in the lowest third of predictions, 126 EUR in the highest; 118 EUR on average). It covered 85% of the test listings (95% interval 80 to 89%), 88% in the lowest third of predicted prices (79 to 93%) and 83% in the highest (73 to 89%). With the earlier fixed band the top third was at 80%; the difference between the two is not statistically established. The errors grow only weakly with the price (correlation 0.09), so the band cannot be much tighter for modest listings. See the [model card](MODEL_CARD.md).
- **Wider segment (exploratory):** with a radius of 2 to 3 km, all of Madrid, up to 4 guests and 2 bedrooms, or no size limit, the edge over the neighbourhood median stays about 3 EUR (8%) at every radius and grows to 4 to 6 EUR (10 to 15%) when larger apartments are allowed (cross-validation only; `python -m experiments.segment_sensitivity`). See the [model card](MODEL_CARD.md).
- **Amenity index with PCA (exploratory):** replacing the ten amenity dummies with 1 to 3 principal components makes the model worse: CV MAE 39.0 to 39.6 EUR against 37.3 EUR (seed spread 0.2 to 0.4), and 2 to 3 EUR worse on unseen neighbourhoods. The first component is a comfort axis (air conditioning, washer, TV, heating), not the dishwasher and elevator that carry the price signal; `python -m experiments.amenity_index`. See the [model card](MODEL_CARD.md).

Intended use, out-of-scope uses and results by group are in the [model card](MODEL_CARD.md).

## Documentation

| | |
|---|---|
| [Project site](https://mpartovifar.github.io/fairnight/) | The whole project on one page |
| [Report](docs/report-en.md) | Summary of the project ([Español](docs/report-es.md), [Deutsch](docs/report-de.md)) |
| [Q&A notes](docs/qa-en.md) | Short answers to likely questions ([Español](docs/qa-es.md), [Deutsch](docs/qa-de.md)) |
| [Model card](MODEL_CARD.md) | What the model does, its use and its limits |
| [Architecture](ARCHITECTURE.md) · [Workflow](WORKFLOW.md) | How the repository is built and how work moves through it (CC BY 4.0, credit required for reuse) |
| [Using the model](docs/USING_THE_MODEL.md) | Inputs, limits and licence for reuse, with a tested Flask API example |
| [Deployment guides](docs/DEPLOYMENT_GUIDES.md) | Render, Docker with monitoring, and Streamlit |
| [Data notice](DATA_NOTICE.md) | Sources, licences and terms of use |
| [Tech stack](docs/tech-stack.md) | Tools and libraries |
| [ML Test Score](docs/ml-test-score.md) | Self-assessment against the Google rubric, with the evidence for each test |
| [Changelog](CHANGELOG.md) | History of changes |

## How to cite

See [CITATION.cff](CITATION.cff); GitHub shows a "Cite this repository" button. Please also cite the Inside Airbnb dataset.

```bibtex
@software{partovifar_fairnight_2026,
  author  = {Partovifar, Michael Arman},
  title   = {Madrid Airbnb Price Helper},
  year    = {2026},
  url     = {https://github.com/mpartovifar/fairnight},
  license = {MIT}
}
```

## Licence

The code is released under the MIT licence (see [LICENSE](LICENSE)). The documents (READMEs, reports, presentations, figures) are released under CC BY 4.0 (see [LICENSE-DOCS.md](LICENSE-DOCS.md)). The data is not part of this repository and keeps its own licence (see Data and [DATA_NOTICE.md](DATA_NOTICE.md)).

## Author

Michael Arman Partovifar · [GitHub](https://github.com/mpartovifar)
