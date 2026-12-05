"""Process raw data from data/raw into data/processed.

Target: nightly price a first-time host should charge for a small apartment
(entire home, up to 2 guests, up to 1 bedroom) in Madrid.

Training rows are limited to central (about a 20 min walk from Puerta del Sol),
active (a review in the last year) and well-rated (>= 4) listings, so the model
learns prices that work for good central listings.

Only features a first-time host knows before listing are kept. Reviews, review
scores, host history and the price-quote columns are excluded: a new listing has
no reviews, and the quote columns are the price itself (leakage).

Run from the repo root:  python -m src.data_processing
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

RAW_PATH = Path("data/raw/listings.csv.gz")
METRO_PATH = Path("data/raw/metro-stations/stations.json")  # OpenStreetMap (ODbL), via Overpass
REVIEWS_PATH = Path("data/raw/reviews.csv.gz")
OUT_PATH = Path("data/processed/listings-clean.csv")
MARKET_INDEX_NAME = "market-index.json"  # written next to the table: the price level of the snapshot
REVIEWS_OUT_PATH = Path("data/processed/review-aggregates.csv")
SNAPSHOT_DATE = "2026-09-17"  # Inside Airbnb Madrid snapshot

PRICE_MIN, PRICE_MAX = 20, 300  # EUR per night; removes obvious errors/outliers
MIN_RECENT_REVIEWS = 1  # keeps listings that are actually being booked
MAX_QUOTE_NIGHTS = 14  # price is a quote for a stay; long stays carry big discounts
MIN_RATING = 4.0  # overall guest rating (1-5); listings without a rating are dropped
# "Central" = about a 20 min walk from Puerta del Sol: 20 min at 5 km/h = 1.67 km of
# street, roughly 1.3 km in a straight line (street distance is ~1.3x longer).
MAX_DIST_KM = 1.3
SOL = (40.4168, -3.7038)  # Puerta del Sol, city centre

DENSITY_RADIUS_KM = 0.25  # competition: other listings within 250 m

# Approximate coordinates of main attractions (lat, lon).
LANDMARKS = {
    "plaza_mayor": (40.4155, -3.7074),
    "prado_museum": (40.4138, -3.6921),
    "retiro_park": (40.4200, -3.6888),
    "royal_palace": (40.4180, -3.7143),
}

KEY_AMENITIES = {
    "wifi": "Wifi",
    "kitchen": "Kitchen",
    "air_conditioning": "Air conditioning",
    "heating": "Heating",
    "washer": "Washer",
    "elevator": "Elevator",
    "tv": "TV",
    "workspace": "Dedicated workspace",
    "dishwasher": "Dishwasher",
    "self_check_in": "Self check-in",
}


def parse_price(series: pd.Series) -> pd.Series:
    """'$1,200.00' -> 1200.0"""
    return pd.to_numeric(series.astype(str).str.replace(r"[$,]", "", regex=True), errors="coerce")


def parse_bathrooms(series: pd.Series) -> pd.Series:
    """'1.5 baths' -> 1.5, 'Half-bath' -> 0.5, '0 baths' -> 0."""
    text = series.fillna("").str.lower()
    number = pd.to_numeric(text.str.extract(r"(\d+\.?\d*)")[0], errors="coerce")
    return number.where(~text.str.contains("half"), 0.5)


def haversine_km(lat, lon, lat0=SOL[0], lon0=SOL[1]):
    lat, lon, lat0, lon0 = map(np.radians, (lat, lon, lat0, lon0))
    a = np.sin((lat - lat0) / 2) ** 2 + np.cos(lat) * np.cos(lat0) * np.sin((lon - lon0) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(a))


def load_metro(path: Path = METRO_PATH) -> np.ndarray:
    """Return an (n, 2) array of metro station (lat, lon) from the OSM download."""
    elements = json.loads(Path(path).read_text(encoding="utf-8"))["elements"]
    return np.array([[e["lat"], e["lon"]] for e in elements if "lat" in e])


def nearest_km(lat, lon, points: np.ndarray) -> np.ndarray:
    """Distance in km from each (lat, lon) to the nearest of `points` (n, 2)."""
    lat = np.asarray(lat)[:, None]
    lon = np.asarray(lon)[:, None]
    return haversine_km(lat, lon, points[None, :, 0], points[None, :, 1]).min(axis=1)


def listing_density(lat, lon, all_lat, all_lon, radius_km: float = DENSITY_RADIUS_KM) -> np.ndarray:
    """Number of OTHER listings (all Madrid) within `radius_km`. Never uses price."""
    d = haversine_km(
        np.asarray(lat)[:, None], np.asarray(lon)[:, None],
        np.asarray(all_lat)[None, :], np.asarray(all_lon)[None, :],
    )
    return (d <= radius_km).sum(axis=1) - 1  # minus the listing itself


def market_index(raw: pd.DataFrame) -> tuple:
    """Price level of a snapshot: the median quoted price of ALL small entire homes in the whole file.

    "Small entire home" = entire home, up to 2 guests, quote for a stay of up to MAX_QUOTE_NIGHTS nights, price
    between PRICE_MIN and PRICE_MAX. It is taken before the central, rating and activity filters, and it needs
    no label of the listings being predicted, so a user of the model can read it from a fresh snapshot.
    The price level moves with the season and events (about 30 EUR between March, June and September 2026),
    so a model trained on one snapshot is rescaled by index(new) / index(training) for another one.

    Returns (index in EUR, number of listings it is based on)."""
    price = parse_price(raw["price"])
    nights = (
        pd.to_datetime(raw["price_quote_checkout_date"]) - pd.to_datetime(raw["price_quote_checkin_date"])
    ).dt.days
    keep = (
        (raw["room_type"] == "Entire home/apt") & (raw["accommodates"] <= 2) & (nights <= MAX_QUOTE_NIGHTS)
        & price.between(PRICE_MIN, PRICE_MAX)
    )
    return float(price[keep].median()), int(keep.sum())


def rescale(values, from_index: float, to_index: float):
    """Move prices, or the lower and upper residuals of the typical range, from one price level to another."""
    return np.asarray(values, dtype=float) * (to_index / from_index)


def aggregate_reviews(path: Path = REVIEWS_PATH, snapshot: str = SNAPSHOT_DATE) -> pd.DataFrame:
    """Per-listing review summary from the detailed reviews file (dates only; text is not read).

    Columns: listing_id, reviews_total, last_review, reviews_last_12m.
    Used for exploratory analysis and to cross-check the listing table; never as model features.
    """
    rev = pd.read_csv(path, usecols=["listing_id", "date"], parse_dates=["date"])
    cutoff = pd.Timestamp(snapshot) - pd.DateOffset(years=1)
    agg = rev.groupby("listing_id")["date"].agg(reviews_total="size", last_review="max")
    recent = rev[rev["date"] > cutoff].groupby("listing_id").size()
    agg["reviews_last_12m"] = recent.reindex(agg.index).fillna(0).astype(int)
    return agg.reset_index()


def neighbourhood_location_score(raw: pd.DataFrame, min_listings: int = 10) -> pd.Series:
    """Mean guest 'location' rating (1-5) per neighbourhood, over ALL Madrid listings.

    It describes how guests rate the area, not the listing, so a new host can use it.
    It is built from other people's ratings, never from price. Neighbourhoods with
    fewer than `min_listings` rated listings fall back to their district mean.
    """
    rated = raw.dropna(subset=["review_scores_location"])
    by_nb = rated.groupby("neighbourhood_cleansed")["review_scores_location"].agg(["mean", "count"])
    by_district = rated.groupby("neighbourhood_group_cleansed")["review_scores_location"].mean()
    district_of = raw.drop_duplicates("neighbourhood_cleansed").set_index("neighbourhood_cleansed")[
        "neighbourhood_group_cleansed"
    ]
    fallback = district_of.map(by_district)
    score = by_nb["mean"].where(by_nb["count"] >= min_listings)
    return score.reindex(district_of.index).fillna(fallback).round(3)


def select_segment(
    df: pd.DataFrame,
    log=print,
    min_rating: float = MIN_RATING,
    max_dist_km: float | None = MAX_DIST_KM,
    max_guests: int | None = 2,
    max_bedrooms: int | None = 1,
) -> pd.DataFrame:
    """Keep small entire-home listings with a valid short-stay price.

    The defaults are the project's segment. The other values exist for the sensitivity check in
    experiments/segment_sensitivity.py: None removes that restriction."""
    df = df.copy()
    df["price_eur"] = parse_price(df["price"])
    log(f"raw listings: {len(df)}")

    df = df[df["room_type"] == "Entire home/apt"]
    log(f"entire homes: {len(df)}")
    if max_guests is not None:
        df = df[df["accommodates"] <= max_guests]
    if max_bedrooms is not None:
        df = df[df["bedrooms"].fillna(1) <= max_bedrooms]
    log(f"<={max_guests} guests, <={max_bedrooms} bedroom: {len(df)}")
    df = df[df["price_eur"].notna()]
    log(f"with price: {len(df)}")

    nights = (
        pd.to_datetime(df["price_quote_checkout_date"]) - pd.to_datetime(df["price_quote_checkin_date"])
    ).dt.days
    log(f"listings with a price but no quote dates (dropped by the next filter): {int(nights.isna().sum())}")
    df = df[nights <= MAX_QUOTE_NIGHTS]
    log(f"price quoted for a stay of <= {MAX_QUOTE_NIGHTS} nights: {len(df)}")
    df = df[df["price_eur"].between(PRICE_MIN, PRICE_MAX)]
    log(f"price between {PRICE_MIN} and {PRICE_MAX} EUR: {len(df)}")
    df = df.drop_duplicates("id")
    log(f"after dropping duplicate ids: {len(df)}")
    # Learn only from prices that work: keep listings with a review in the last year.
    # Reviews pick the rows; they are never used as model features.
    df = df[df["number_of_reviews_ltm"] >= MIN_RECENT_REVIEWS]
    log(f"active listings (>= {MIN_RECENT_REVIEWS} review in the last year): {len(df)}")
    df = df[df["review_scores_rating"] >= min_rating]
    log(f"guest rating >= {min_rating}: {len(df)}")
    if max_dist_km is not None:
        df = df[haversine_km(df["latitude"], df["longitude"]) <= max_dist_km]
    log(f"central (within {max_dist_km} km of Puerta del Sol): {len(df)}")
    return df


def engineer_features(
    df: pd.DataFrame, location_score: pd.Series, metro: np.ndarray, all_listings: pd.DataFrame
) -> pd.DataFrame:
    """Build the modelling table: id, target and host-known features."""
    amenities = df["amenities"].apply(json.loads)
    out = pd.DataFrame(index=df.index)
    out["id"] = df["id"]
    out["price_eur"] = df["price_eur"]
    out["district"] = df["neighbourhood_group_cleansed"]
    out["neighbourhood"] = df["neighbourhood_cleansed"]
    out["location_score"] = df["neighbourhood_cleansed"].map(location_score)
    out["latitude"] = df["latitude"]
    out["longitude"] = df["longitude"]
    out["dist_center_km"] = haversine_km(df["latitude"], df["longitude"]).round(3)

    out["dist_metro_km"] = nearest_km(df["latitude"], df["longitude"], metro).round(3)
    landmarks = np.array(list(LANDMARKS.values()))
    out["dist_landmark_km"] = nearest_km(df["latitude"], df["longitude"], landmarks).round(3)
    out["listing_density"] = listing_density(
        df["latitude"], df["longitude"], all_listings["latitude"], all_listings["longitude"]
    )

    top_types = df["property_type"].value_counts().head(3).index
    out["property_type"] = df["property_type"].where(df["property_type"].isin(top_types), "Other")
    out["accommodates"] = df["accommodates"]
    out["bedrooms"] = df["bedrooms"]
    out["is_studio"] = (df["bedrooms"] == 0).astype(int)
    out["beds"] = df["beds"]
    out["bathrooms"] = parse_bathrooms(df["bathrooms_text"])
    out["minimum_nights"] = df["minimum_nights"]
    out["amenities_count"] = amenities.apply(len)
    for name, label in KEY_AMENITIES.items():
        out[f"has_{name}"] = amenities.apply(lambda a, lab=label: int(lab in a))
    return out.reset_index(drop=True)


def main(
    raw_path: Path = RAW_PATH,
    out_path: Path = OUT_PATH,
    min_rating: float = MIN_RATING,
    metro_path: Path = METRO_PATH,
) -> pd.DataFrame:
    raw = pd.read_csv(raw_path, low_memory=False)
    segment = select_segment(raw, min_rating=min_rating)
    table = engineer_features(segment, neighbourhood_location_score(raw), load_metro(metro_path), raw)
    # imported here: validation itself reads this module's constants
    from src.validation import assert_market_index, assert_valid

    assert_valid(table)  # stop on a table that does not match the schema, before it is saved
    index, listings_in_index = market_index(raw)
    assert_market_index(index)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out_path, index=False)
    info = {"snapshot": SNAPSHOT_DATE, "market_index_eur": round(index, 2), "listings": listings_in_index}
    (out_path.parent / MARKET_INDEX_NAME).write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    # reviews file next to the listings file, aggregates next to the main output
    reviews_path = raw_path.parent / REVIEWS_PATH.name if raw_path != RAW_PATH else REVIEWS_PATH
    reviews_out = out_path.parent / REVIEWS_OUT_PATH.name if out_path != OUT_PATH else REVIEWS_OUT_PATH
    aggregate_reviews(reviews_path).to_csv(reviews_out, index=False)
    print(f"saved {table.shape[0]} rows x {table.shape[1]} columns to {out_path}")
    return table


if __name__ == "__main__":
    main()
