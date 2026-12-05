# Using the model in your own project

This guide is for developers who want to call the Madrid price model from their own Python code, for example from a Flask API. Written in English only; the project overview is also available in [Español](../README-es.md) and [Deutsch](../README-de.md).

**What you get:** a LightGBM model that suggests a nightly price, with a typical range, for a small entire apartment in six central Madrid neighbourhoods. **What it is not:** an exact price. The error is about 33 EUR per night on held-out listings. Read [Limits](#limits-your-api-should-enforce) before you put it behind a public endpoint.

## Choose your path

| You want | Use | Guide |
|---|---|---|
| To call the model from a script or notebook | Section 4 below | this page |
| A small API for a course or portfolio | Flask or FastAPI, on Render | [DEPLOYMENT_GUIDES.md, A](DEPLOYMENT_GUIDES.md#a-course-or-portfolio-project) |
| A service closer to production | FastAPI in Docker, with logging and monitoring | [DEPLOYMENT_GUIDES.md, B](DEPLOYMENT_GUIDES.md#b-closer-to-a-real-product) |
| To share a demo with people (not other programs) | Streamlit | [DEPLOYMENT_GUIDES.md, C](DEPLOYMENT_GUIDES.md#c-quick-sharing-with-streamlit) |

The model is not tied to any framework: it is a Python pickle that any Python 3.12 code with the pinned packages can load. Other languages need a Python service in front of it.

## 1. Files you need

Copy these four files from [`models/`](../models/) and keep them in one folder:

| File | What it is |
|---|---|
| `final-model.pkl` | The model |
| `SHA256SUMS` | Checksums, used to check the pickle before it is opened |
| `prediction-range.json` | The typical range: a band whose width follows the predicted price (`scale_*`, `lower_z`, `upper_z`), plus the fixed band (`lower_residual`, `upper_residual`) as a reference |
| `app-metadata.json` | The input columns, valid neighbourhoods with their location scores, and valid property types |

### Compatibility promise

If you copied these files earlier, newer versions will not break your code:

- `lower_residual` and `upper_residual` stay in `prediction-range.json`, with the meaning "the fixed band around the prediction". They will not be renamed or removed. Code that reads only these two keys keeps working and gets the fixed band.
- New keys are only ever **added** (for example `scale_slope`, `scale_intercept`, `scale_floor`, `lower_z`, `upper_z`, which make the band depend on the predicted price). Read keys by name and ignore the ones you do not know.
- The input columns in `app-metadata.json` and the pickle format change only with a new model, which is announced in [`CHANGELOG.md`](../CHANGELOG.md) and the [model card](../MODEL_CARD.md).
- If your own `SHA256SUMS` lists `prediction-range.json`, update that line when you replace the file. Ours lists only the `.pkl` files.

To use the price-dependent band, copy the small `band()` function from [`examples/flask-api/app.py`](../examples/flask-api/app.py).

## 2. Install the same versions

The model is a pickle. Under other versions of lightgbm, scikit-learn or pandas it can fail to load or give different results. Use Python 3.12 and the pins in [`examples/flask-api/requirements.txt`](../examples/flask-api/requirements.txt):

```
pip install -r examples/flask-api/requirements.txt
```

## 3. Inputs

| Field | Type | Allowed values | Default in the example API |
|---|---|---|---|
| `neighbourhood` | text | `Embajadores`, `Universidad`, `Palacio`, `Sol`, `Cortes`, `Justicia` | required |
| `studio` | true / false | studio (no bedroom) or one-bedroom | `false` |
| `guests` | number | 1 or 2 | 2 |
| `beds` | number | 1 or 2 | 1 |
| `bathrooms` | number | 1, 1.5 or 2 | 1 |
| `min_nights` | whole number | 1 to 30 | 2 |
| `property_type` | text | `Entire condo`, `Entire loft`, `Entire rental unit`, `Other` | `Entire rental unit` |
| `amenities` | object of true / false | `has_wifi`, `has_kitchen`, `has_air_conditioning`, `has_heating`, `has_washer`, `has_elevator`, `has_tv`, `has_workspace`, `has_dishwasher`, `has_self_check_in` | wifi and kitchen on, the rest off |

The model itself takes the 19 columns listed in `app-metadata.json` (`feature_columns`), in that order. `location_score` comes from the neighbourhood, and `bedrooms` and `is_studio` come from `studio`. [`examples/flask-api/app.py`](../examples/flask-api/app.py) shows the mapping in `build_row`.

## 4. Quick start (plain Python)

Run from a folder that has `models/` next to your script. This checks the checksum, then loads the model and predicts:

```python
import hashlib
import json
from pathlib import Path

import joblib
import pandas as pd

MODELS = Path("models")

# 1. Only open the pickle if it matches its checksum (pickles can run code when loaded).
sums = dict(line.split("  ", 1)[::-1] for line in (MODELS / "SHA256SUMS").read_text().splitlines() if line.strip())
if sums["final-model.pkl"] != hashlib.sha256((MODELS / "final-model.pkl").read_bytes()).hexdigest():
    raise RuntimeError("final-model.pkl does not match its checksum")
model = joblib.load(MODELS / "final-model.pkl")

meta = json.loads((MODELS / "app-metadata.json").read_text())
price_range = json.loads((MODELS / "prediction-range.json").read_text())

# 2. One listing: a one-bedroom in Sol for 2 guests, with wifi and a kitchen.
amenities = {flag: 0 for flag in meta["feature_columns"] if flag.startswith("has_")}
amenities.update(has_wifi=1, has_kitchen=1)
row = pd.DataFrame([{
    "neighbourhood": "Sol", "location_score": meta["neighbourhoods"]["Sol"], "property_type": "Entire rental unit",
    "accommodates": 2, "bedrooms": 1, "is_studio": 0, "beds": 1, "bathrooms": 1.0, "minimum_nights": 2, **amenities,
}])[meta["feature_columns"]]

# 3. Price and typical range (clipped to the 20 to 300 EUR the model was trained on).
price = min(max(float(model.predict(row)[0]), 20), 300)
# The band follows the model's past errors at this price (a bit narrower for cheap listings, wider for dear ones).
scale = max(price_range["scale_slope"] * price + price_range["scale_intercept"], price_range["scale_floor"])
low = max(20, price + price_range["lower_z"] * scale)
high = min(300, price + price_range["upper_z"] * scale)
print(f"suggested price: {price:.0f} EUR, typical range {low:.0f} to {high:.0f} EUR")
```

## 5. A Flask API

A tested example is in [`examples/flask-api/`](../examples/flask-api/). It validates the input, checks the checksum at start-up, and has three routes: `GET /health`, `GET /options` (the allowed values) and `POST /predict`.

```
cd examples/flask-api
pip install -r requirements.txt
flask --app app run
```

Ask for a prediction:

```
curl -X POST http://127.0.0.1:5000/predict \
  -H "Content-Type: application/json" \
  -d '{"neighbourhood": "Embajadores"}'
```

Example response (the values depend on the committed model):

```json
{"price_eur": 150, "range_eur": {"high": 212, "low": 101}, "note": "A reference range for a first-time host, not an exact price. Prices are at the September 2026 level."}
```

Invalid input gets HTTP 400 and a message, for example `{"error": "'neighbourhood' must be one of ['Embajadores', ...]"}`.

If your project keeps the model files somewhere else, set the `MODELS_DIR` environment variable to that folder.

### Deploying

For Render step by step, a FastAPI version, a Docker image with monitoring, and a Streamlit option, see [DEPLOYMENT_GUIDES.md](DEPLOYMENT_GUIDES.md). The start command for this Flask example is:

```
gunicorn --chdir examples/flask-api "app:create_app()"
```

The example was run locally with the Flask development server and with gunicorn, and its tests run in CI. It was **not** deployed to a hosting service for this guide.

## Limits your API should enforce

These come from the [model card](../MODEL_CARD.md), which has the evidence.

- **Scope:** only the six neighbourhoods above, entire apartments (studio or one bedroom), up to 2 guests. Reject anything else, as the example does. The model has never seen other areas or cities, and a prediction for them would be meaningless. For other cities you would need to retrain: see `python -m src.data_processing` and `python -m src.training` in the [detailed README](../readme_detailed.md).
- **Accuracy:** a mean error of about 33 EUR per night, only 3 EUR better than predicting the neighbourhood median. Present it as a reference range, not as the price.
- **The range has a fixed width** of about 118 EUR for every listing. It covered 85% of test listings, and less at the top of the price range.
- **Prices are at the September 2026 level.** The price level moved by about 30 EUR in three months in the project's own time check, and nothing here monitors drift. Retrain on fresh data before relying on it later.
- **The price is a quote for a stay of up to 14 nights.** Shorter and longer stays differ.
- **Fairness checks are limited.** There are no personal or demographic attributes in the data, and results by neighbourhood and by flat type are in the model card. Studios are over-predicted by about 11 EUR on average.

## Security

- **Never load a pickle you did not check.** Loading one can run arbitrary code. Verify `SHA256SUMS` first, as both examples do, and only take the files from this repository's `main` branch or a release you trust.
- The checksum guards against accidental or malicious changes to the files. It does not make an untrusted pickle safe to open.
- The example API runs no code from requests, and reads only validated fields. Put it behind your host's HTTPS, and add rate limiting if the endpoint is public.
- Report vulnerabilities as described in [SECURITY.md](../SECURITY.md).

## Licence, data and credit

- **Code:** MIT ([LICENSE](../LICENSE)). **Documents:** CC BY 4.0 ([LICENSE-DOCS.md](../LICENSE-DOCS.md)).
- **The model is derived from Inside Airbnb data** (CC BY 4.0). If you reuse the model, keep the credit to [Inside Airbnb](https://insideairbnb.com/get-the-data/) and read [DATA_NOTICE.md](../DATA_NOTICE.md). Do not republish the raw data.
- This is an independent project, not affiliated with or endorsed by Airbnb, Inc. or Inside Airbnb.
- **To cite the project:** see [CITATION.cff](../CITATION.cff).

## Troubleshooting

| Problem | Likely cause and fix |
|---|---|
| Error when loading the model (`ModuleNotFoundError`, `AttributeError`, or a version warning) | Different package versions. Install the pins from section 2 on Python 3.12. |
| `does not match its checksum` | The pickle was changed or is from a different commit than `SHA256SUMS`. Copy both files from the same commit. |
| `SHA256SUMS is missing` | Copy `SHA256SUMS` next to the model, or set `MODELS_DIR`. |
| HTTP 400 from `/predict` | The input is outside the allowed values. See section 3, or call `GET /options`. |
| Every price looks too high or too low for your market | The model is trained on central Madrid, September 2026 prices. See the limits above. |
