# Madrid Airbnb Price Model

**Question:** I'm a first-time host with a small studio or one-bedroom apartment for up to 2 guests in central Madrid (within about a 20-minute walk of Puerta del Sol). What nightly price should I charge to compete with well-rated listings?

A machine learning project that suggests a data-driven nightly price so new hosts don't overprice or underprice their listing.

## Data

Source: [Inside Airbnb](https://insideairbnb.com/get-the-data/), Madrid, snapshot of 17 September 2026.

Data is not stored in this repo. Download these files and put them in `data/raw/`:
- `listings.csv.gz` (detailed listings)
- `reviews.csv.gz` (detailed reviews)
- `neighbourhoods.geojson`
- `calendar.csv.gz` (optional)

Metro station coordinates: OpenStreetMap contributors (ODbL), downloaded with the Overpass API into `data/raw/metro-stations/stations.json`:

```
curl -A "ml-study-project" -o data/raw/metro-stations/stations.json \
  --data-urlencode 'data=[out:json][timeout:60];(node["station"="subway"](40.30,-3.85,40.55,-3.55););out;' \
  https://overpass-api.de/api/interpreter
```

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Structure

- `data/`: `raw`, `processed`, `train`, `test` (contents gitignored)
- `notebooks/`: `01-data-sources`, `02-cleaning-eda`, `03-training-evaluation`
- `src/`: `data_processing.py`, `training.py`, `evaluation.py`
- `models/`: trained models (`trained-model-<n>.pkl`, `final-model.pkl`)
- `app-streamlit/`: demo app
- `docs/`: presentations and report
