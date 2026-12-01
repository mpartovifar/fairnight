"""Shared synthetic fixtures. The real Airbnb data is not in the repo, so tests never read it."""
import json

import numpy as np
import pandas as pd
import pytest

AMENITY_FLAGS = [
    "has_wifi", "has_kitchen", "has_air_conditioning", "has_heating", "has_washer",
    "has_elevator", "has_tv", "has_workspace", "has_dishwasher", "has_self_check_in",
]
SCORES = {"Alpha": 4.70, "Beta": 4.85, "Gamma": 4.90}


def make_table(n: int = 450, seed: int = 0) -> pd.DataFrame:
    """A table shaped like data/processed/listings-clean.csv, with a known price rule plus noise."""
    rng = np.random.default_rng(seed)
    nb = rng.choice(list(SCORES), n)
    flags = {f: rng.integers(0, 2, n) for f in AMENITY_FLAGS}
    studio = rng.integers(0, 2, n)
    price = 120 + 25 * flags["has_dishwasher"] + 15 * flags["has_elevator"] - 10 * studio + rng.normal(0, 15, n)
    df = pd.DataFrame({
        "id": np.arange(n),
        "price_eur": price.clip(20, 300).round(2),
        "district": "Centro",
        "neighbourhood": nb,
        "location_score": [SCORES[x] for x in nb],
        "latitude": 40.41 + rng.normal(0, 0.003, n),
        "longitude": -3.70 + rng.normal(0, 0.003, n),
        "dist_center_km": rng.uniform(0, 1.3, n),
        "dist_metro_km": rng.uniform(0, 0.5, n),
        "dist_landmark_km": rng.uniform(0, 1.3, n),
        "listing_density": rng.integers(50, 800, n),
        "property_type": rng.choice(["Entire rental unit", "Entire loft", "Other"], n),
        "accommodates": rng.integers(1, 3, n),
        "bedrooms": 1 - studio,
        "is_studio": studio,
        "beds": rng.integers(1, 3, n).astype(float),
        "bathrooms": rng.choice([1.0, 1.5, 2.0], n),
        "minimum_nights": rng.integers(1, 30, n).astype(float),
        "amenities_count": rng.integers(10, 60, n),
        **flags,
    })
    df.loc[rng.choice(n, 10, replace=False), "beds"] = np.nan  # missing values the pipeline must impute
    df.loc[rng.choice(n, 20, replace=False), "minimum_nights"] = np.nan
    return df


@pytest.fixture
def table() -> pd.DataFrame:
    return make_table()


def raw_listings() -> pd.DataFrame:
    """Raw-listings rows built so that each one tests exactly one filter of select_segment."""
    sol = {"latitude": 40.4168, "longitude": -3.7038}
    base = {"room_type": "Entire home/apt", "accommodates": 2, "bedrooms": 1.0, "price": "$150.00",
            "price_quote_checkin_date": "2026-10-01", "price_quote_checkout_date": "2026-10-03",
            "number_of_reviews_ltm": 5, "review_scores_rating": 4.8, **sol}
    rows = [
        {"id": 1},                                            # kept
        {"id": 2, "room_type": "Private room"},               # dropped: not an entire home
        {"id": 3, "accommodates": 4},                         # dropped: too many guests
        {"id": 4, "bedrooms": 2.0},                           # dropped: too many bedrooms
        {"id": 5, "price": None},                             # dropped: no price
        {"id": 6, "price_quote_checkout_date": "2026-11-01"},  # dropped: 31-night quote
        {"id": 7, "price": "$10.00"},                         # dropped: price below 20
        {"id": 8, "price": "$500.00"},                        # dropped: price above 300
        {"id": 9, "number_of_reviews_ltm": 0},                # dropped: not active
        {"id": 10, "review_scores_rating": 3.5},              # dropped: rating below 4
        {"id": 11, "review_scores_rating": None},             # dropped: no rating
        {"id": 12, "latitude": 40.50, "longitude": -3.60},    # dropped: far from the centre
        {"id": 1},                                            # duplicate id: counted once
        {"id": 13, "bedrooms": None},                         # kept: missing bedrooms count as 1
    ]
    return pd.DataFrame([{**base, **r} for r in rows])


@pytest.fixture
def raw() -> pd.DataFrame:
    return raw_listings()


def make_raw_snapshot(n: int = 560, seed: int = 1):
    """A synthetic raw snapshot shaped like the Inside Airbnb files: (listings, reviews, metro stations).

    Most rows pass every filter of the pipeline; a few each fail one. The price follows a known rule
    (amenities and apartment type plus noise), so a working model must beat the neighbourhood median.
    """
    from src.data_processing import KEY_AMENITIES  # labels used in the amenities column

    rng = np.random.default_rng(seed)
    nb = rng.choice(list(SCORES), n)
    flags = {name: rng.integers(0, 2, n) for name in KEY_AMENITIES}
    studio = rng.integers(0, 2, n)
    price = 120 + 25 * flags["dishwasher"] + 15 * flags["elevator"] - 10 * studio + rng.normal(0, 15, n)
    amenities = [
        json.dumps([label for name, label in KEY_AMENITIES.items() if flags[name][i]] + ["Smoke alarm"])
        for i in range(n)
    ]
    listings = pd.DataFrame({
        "id": np.arange(1, n + 1),
        "room_type": "Entire home/apt",
        "accommodates": rng.integers(1, 3, n),
        "bedrooms": (1 - studio).astype(float),
        "price": [f"${p:.2f}" for p in price.clip(20, 300)],
        "price_quote_checkin_date": "2026-10-01",
        "price_quote_checkout_date": "2026-10-03",
        "number_of_reviews_ltm": rng.integers(1, 30, n),
        "review_scores_rating": rng.uniform(4.2, 5.0, n).round(2),
        "review_scores_location": [SCORES[x] for x in nb],
        "latitude": 40.4168 + rng.normal(0, 0.003, n),
        "longitude": -3.7038 + rng.normal(0, 0.004, n),
        "neighbourhood_cleansed": nb,
        "neighbourhood_group_cleansed": "Centro",
        "property_type": rng.choice(["Entire rental unit", "Entire loft", "Entire condo"], n),
        "beds": rng.integers(1, 3, n).astype(float),
        "bathrooms_text": rng.choice(["1 bath", "1.5 baths", "2 baths"], n),
        "minimum_nights": rng.integers(1, 30, n).astype(float),
        "amenities": amenities,
    })
    listings.loc[rng.choice(n, 10, replace=False), "beds"] = np.nan  # the pipeline must impute these
    rejected = listings.sample(30, random_state=seed).assign(room_type="Private room", id=lambda d: d["id"] + n)
    listings = pd.concat([listings, rejected], ignore_index=True)  # dropped by the "entire home" filter
    reviews = pd.DataFrame({"listing_id": listings["id"], "date": "2026-03-01"})
    metro = {"elements": [{"lat": 40.4170 + 0.001 * k, "lon": -3.7040 + 0.001 * k} for k in range(4)]}
    return listings, reviews, metro


@pytest.fixture
def raw_snapshot(tmp_path):
    """The synthetic snapshot written to disk the way the pipeline expects it. Returns the three paths."""
    listings, reviews, metro = make_raw_snapshot()
    raw_dir = tmp_path / "data" / "raw"
    (raw_dir / "metro-stations").mkdir(parents=True)
    listings.to_csv(raw_dir / "listings.csv.gz", index=False)
    reviews.to_csv(raw_dir / "reviews.csv.gz", index=False)
    (raw_dir / "metro-stations" / "stations.json").write_text(json.dumps(metro))
    return {"raw": raw_dir / "listings.csv.gz", "metro": raw_dir / "metro-stations" / "stations.json",
            "processed": tmp_path / "data" / "processed" / "listings-clean.csv", "root": tmp_path}


@pytest.fixture
def fast_models(monkeypatch):
    """Same six model families and pipelines, one setting each instead of the full grid, so CI stays fast."""
    from src import training as tr

    real = tr.model_specs
    monkeypatch.setattr(
        tr, "model_specs",
        lambda X: {name: (est, {k: v[:1] for k, v in grid.items()}) for name, (est, grid) in real(X).items()},
    )
