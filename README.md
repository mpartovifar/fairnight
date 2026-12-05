# Madrid Airbnb Price Helper

**English** | [Español](README-es.md) | [Deutsch](README-de.md)

[![CI](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml/badge.svg)](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml)
[![Pages](https://github.com/mpartovifar/fairnight/actions/workflows/pages.yml/badge.svg)](https://mpartovifar.github.io/fairnight/)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Code licence](https://img.shields.io/badge/code-MIT-green)

An end-to-end ML project: suggests a nightly price, with a typical range, for a small apartment in central Madrid. Public data in, validated pipeline, tested model, three-language demo out.

| | |
|---|---|
| **Try it** | [Live demo](https://fairnight-6v5dm3nmbp2qjruylb5xrb.streamlit.app/) · [Project site](https://mpartovifar.github.io/fairnight/) (EN, ES, DE) |
| **Use the model in your project** | [Guide with tested Flask and FastAPI examples](docs/USING_THE_MODEL.md) · [Deployment guides](docs/DEPLOYMENT_GUIDES.md) (Render, Docker, Streamlit) |
| **Read the judgement calls** | [Model card](MODEL_CARD.md) · [ML Test Score self-review](docs/ml-test-score.md) |
| **Everything else** | [Detailed README](readme_detailed.md) (data, method, reproduction, structure) · [Slides](docs/presentation-en.pptx) |

## Result

Held-out test of 242 listings, used once. Error is the mean absolute error in EUR per night.

| | Error | 95% interval |
|---|---|---|
| **LightGBM (final model)** | **33.2 EUR** | 30.0 to 36.8 |
| Baseline: median price of the neighbourhood | 36.2 EUR | 32.8 to 40.1 |

- **3.0 EUR (8.4%) better than the baseline**, paired Wilcoxon p = 0.008. R² is about 0.13.
- The 80% range is about 118 EUR wide on average (110 EUR for the cheapest third of predictions, 126 EUR for the dearest) and covered 85% of test listings.
- **What this is worth:** a reference region for a first-time host, not an exact price. The improvement is real but modest, and the rest of this page is about where it holds and where it does not.

## How far I tested it, and what I found

| Check | Result |
|---|---|
| Wider segment: radius 2 to 3 km, all of Madrid, up to 4 guests and 2 bedrooms, any size | Edge over the neighbourhood median stays about 3 EUR (8%) at every radius and grows to 4 to 6 EUR (10 to 15%) when larger apartments are allowed (cross-validation only) |
| Neighbourhood never seen in training | Error is 2.4 EUR higher (39.2 vs 36.7 EUR); still 1.1 EUR better than a location-free baseline |
| Another point in time (June vs September 2026) | The price level moved about 30 EUR; error 42 to 50 EUR, range coverage 57 to 73% |
| Same, after rescaling by a market index of each snapshot | Bias gone (mean error within 3 EUR), error 36 to 40 EUR, coverage 67 to 84%. **But the edge over the neighbourhood median shrinks to about 1 EUR on new listings (p = 0.18).** The demo has a price-level field for this |
| More data: earlier snapshots in training | No clear gain (32.7 to 33.2 vs 33.2 EUR): most listings are the same flats |
| More features: distances, density, coordinates | No gain (CV 37.2 vs 37.5 EUR, noise about 1.8) |
| Amenity dummies replaced by 1 to 3 PCA components | Worse: CV 39.0 to 39.6 vs 37.3 EUR (seed spread 0.2 to 0.4), and 2 to 3 EUR worse on unseen neighbourhoods. The main component is a comfort axis, not the dishwasher and elevator that carry the price signal |
| What drives the price | Dishwasher and elevator, most likely as a sign of building quality: associations, not causes |

The headline 8.4% is the optimistic case (random split, one snapshot). On new listings at another time the advantage over a good baseline is small. I report that instead of hiding it.

## What is built around the model

- **No leakage by design:** only what a new host knows (no reviews, no coordinates); all preprocessing inside the cross-validation folds; test set touched once; the final model was chosen by cross-validation before the test.
- **Six models and a baseline** compared with grid search; they are not clearly different, and the write-up says so.
- **Data validation:** a schema (type, presence, domain) is checked before training and for every snapshot.
- **Model integrity:** SHA-256 checksums for the model files, verified before the demo loads a pickle; a release-gate test fails if the final model stops beating the baseline.
- **142 tests, 99% coverage**, ruff and bandit in CI, actions pinned to commits, Dependabot.
- **Documented:** a model card (use, out-of-scope use, results by group), a self-assessment against the Google ML Test Score rubric, and a run record for each training.

## Limits

- Central Madrid only (about 1.3 km from Puerta del Sol), 1,209 listings, quoted not realised prices, one training snapshot.
- Cheap listings are overestimated and expensive ones underestimated; the range widens with the predicted price, but only a little (110 to 126 EUR), because the error grows only weakly with the price.
- No year-on-year test and nothing outside the centre. Adding earlier snapshots or Barcelona was explored; it did not clearly help.

## Run it

```
pip install -r requirements.txt
streamlit run app-streamlit/app.py     # the trained models are in models/, no data needed
pip install -r requirements-dev.txt && make check      # lint, security, privacy check, tests
```

Retraining needs the Inside Airbnb files; the steps are in the [detailed README](readme_detailed.md). Español: [README-es.md](README-es.md) · Deutsch: [README-de.md](README-de.md).

*Independent project, not affiliated with Airbnb or Inside Airbnb. Data: Inside Airbnb (CC BY 4.0), see [DATA_NOTICE.md](DATA_NOTICE.md). Code MIT, documents CC BY 4.0. Michael Arman Partovifar · [GitHub](https://github.com/mpartovifar)*
