"""Shared synthetic fixtures. The real Airbnb data is not in the repo, so tests never read it."""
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
