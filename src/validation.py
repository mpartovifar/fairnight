"""Data validation: write down what the model table should look like and check every batch against it.

After "Data Validation for Machine Learning" (Breck et al., 2019) and test Data 1 of the ML Test Score
("feature expectations are captured in a schema"). The schema states, per column, the type, how much may be
missing (presence) and the domain of the values. A batch that breaks it is reported with one line per
anomaly, so a change in the source data (a new Inside Airbnb file format, an empty price column, a unit
change) stops the run instead of silently training on bad rows.

Hard anomalies raise DataValidationError. The thresholds come from the pipeline constants and from the
September 2026 snapshot, with margin; they are expectations to revisit when the data changes on purpose.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from src import data_processing as dp


class DataValidationError(ValueError):
    """The table does not match the schema."""


@dataclass(frozen=True)
class Feature:
    kind: str  # "int", "float" or "string"
    presence: float = 1.0  # smallest share of rows that must have a value
    low: float | None = None  # smallest allowed value (numbers)
    high: float | None = None  # largest allowed value (numbers)
    max_unique: int | None = None  # most distinct values (strings)


FLAGS = [f"has_{name}" for name in dp.KEY_AMENITIES]
MADRID_LAT, MADRID_LON = (40.30, 40.55), (-3.85, -3.55)  # the box used to download the metro stations

SCHEMA = {
    "id": Feature("int"),
    "price_eur": Feature("float", low=dp.PRICE_MIN, high=dp.PRICE_MAX),
    "district": Feature("string", max_unique=25),
    "neighbourhood": Feature("string", max_unique=140),
    "location_score": Feature("float", low=1, high=5),
    "latitude": Feature("float", low=MADRID_LAT[0], high=MADRID_LAT[1]),
    "longitude": Feature("float", low=MADRID_LON[0], high=MADRID_LON[1]),
    "dist_center_km": Feature("float", low=0, high=dp.MAX_DIST_KM + 0.01),
    "dist_metro_km": Feature("float", low=0, high=5),
    "dist_landmark_km": Feature("float", low=0, high=5),
    "listing_density": Feature("int", low=0, high=3000),
    "property_type": Feature("string", max_unique=4),  # the three most common types plus "Other"
    "accommodates": Feature("int", low=1, high=2),
    "bedrooms": Feature("float", presence=0.99, low=0, high=1),  # Inside Airbnb leaves a few blank
    "is_studio": Feature("int", low=0, high=1),
    "beds": Feature("float", presence=0.9, low=0, high=10),
    "bathrooms": Feature("float", presence=0.9, low=0, high=6),
    "minimum_nights": Feature("float", presence=0.8, low=1, high=1125),  # about 11% blank in the 17 Sep 2026 file
    "amenities_count": Feature("int", low=0, high=250),
    **{flag: Feature("int", low=0, high=1) for flag in FLAGS},
}
MIN_ROWS = 100
PRICE_MEDIAN_RANGE = (60, 400)  # a median far outside this means a unit, currency or column problem


def _kind_ok(series: pd.Series, kind: str) -> bool:
    values = series.dropna()
    if kind == "string":
        return bool(values.map(lambda v: isinstance(v, str)).all())
    if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        return False
    if kind == "int":
        return bool((values == np.floor(values)).all())
    return True


def validate_table(df: pd.DataFrame, schema: dict = SCHEMA, min_rows: int = MIN_ROWS) -> list:
    """Return one message per anomaly (empty list: the table matches the schema)."""
    anomalies = []
    if len(df) < min_rows:
        anomalies.append(f"too few rows: {len(df)} (expected at least {min_rows})")
    missing = [name for name in schema if name not in df.columns]
    anomalies += [f"missing column: {name}" for name in missing]
    for name, spec in schema.items():
        if name in missing:
            continue
        col = df[name]
        present = float(col.notna().mean()) if len(col) else 0.0
        if present < spec.presence:
            anomalies.append(f"{name}: only {present:.1%} of rows have a value (expected at least {spec.presence:.0%})")
        if not _kind_ok(col, spec.kind):
            anomalies.append(f"{name}: values are not of type {spec.kind}")
            continue
        values = col.dropna()
        if spec.kind != "string" and len(values):
            if not np.isfinite(values.to_numpy(dtype=float)).all():
                anomalies.append(f"{name}: contains infinite values")
            if spec.low is not None and values.min() < spec.low:
                anomalies.append(f"{name}: minimum {values.min():g} is below the allowed {spec.low:g}")
            if spec.high is not None and values.max() > spec.high:
                anomalies.append(f"{name}: maximum {values.max():g} is above the allowed {spec.high:g}")
        if spec.kind == "string" and spec.max_unique is not None and values.nunique() > spec.max_unique:
            anomalies.append(f"{name}: {values.nunique()} distinct values (expected at most {spec.max_unique})")
    if "id" in df.columns and df["id"].duplicated().any():
        anomalies.append(f"id: {int(df['id'].duplicated().sum())} duplicated listing ids")
    if "price_eur" in df.columns and df["price_eur"].notna().any():
        median = float(df["price_eur"].median())
        if not PRICE_MEDIAN_RANGE[0] <= median <= PRICE_MEDIAN_RANGE[1]:
            anomalies.append(f"price_eur: median {median:.0f} is outside the expected {PRICE_MEDIAN_RANGE}")
    return anomalies


def assert_market_index(index: float) -> float:
    """The snapshot's price level must be a plausible nightly price, like the median of the table."""
    if not np.isfinite(index) or not PRICE_MEDIAN_RANGE[0] <= index <= PRICE_MEDIAN_RANGE[1]:
        raise DataValidationError(f"market index {index} EUR is outside the expected {PRICE_MEDIAN_RANGE}")
    return float(index)


def assert_valid(df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """Raise DataValidationError listing every anomaly; return the table unchanged when it is valid."""
    anomalies = validate_table(df, **kwargs)
    if anomalies:
        raise DataValidationError("data validation failed:\n  - " + "\n  - ".join(anomalies))
    return df
