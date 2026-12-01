import numpy as np
import pandas as pd
import pytest

from src import data_processing as dp
from src import validation as v


def test_a_valid_table_has_no_anomalies_and_is_returned_unchanged(table):
    assert v.validate_table(table) == []
    assert v.assert_valid(table) is table


def has(anomalies, text):
    return any(text in a for a in anomalies)


def test_a_missing_column_is_reported(table):
    assert has(v.validate_table(table.drop(columns=["price_eur"])), "missing column: price_eur")


def test_too_few_rows_are_reported(table):
    assert has(v.validate_table(table.head(20)), "too few rows")


def test_values_outside_the_domain_are_reported(table):
    bad = table.copy()
    bad.loc[0, "price_eur"] = 5000  # the pipeline keeps 20 to 300 EUR
    bad.loc[1, "accommodates"] = 6
    bad.loc[2, "has_wifi"] = 2
    bad.loc[3, "location_score"] = 9
    found = v.validate_table(bad)
    assert has(found, "price_eur: maximum")
    assert has(found, "accommodates: maximum")
    assert has(found, "has_wifi: maximum")
    assert has(found, "location_score: maximum")


def test_too_much_missing_data_is_reported(table):
    bad = table.copy()
    bad.loc[bad.index[:200], "location_score"] = np.nan  # a required feature
    bad.loc[bad.index[:100], "beds"] = np.nan  # 22% missing: above what the schema allows
    found = v.validate_table(bad)
    assert has(found, "location_score: only")
    assert has(found, "beds: only")


def test_the_gaps_seen_in_the_september_2026_file_are_accepted(table):
    """A fresh download of that file has about 11% blank minimum_nights and one blank bedrooms value."""
    ok = table.copy()
    ok.loc[ok.index[: int(len(ok) * 0.11)], "minimum_nights"] = np.nan
    ok.loc[ok.index[-1], "bedrooms"] = np.nan
    assert v.validate_table(ok) == []


def test_much_more_missing_minimum_nights_or_bedrooms_is_still_reported(table):
    bad = table.copy()
    bad.loc[bad.index[: int(len(bad) * 0.25)], "minimum_nights"] = np.nan
    bad.loc[bad.index[: int(len(bad) * 0.05)], "bedrooms"] = np.nan
    found = v.validate_table(bad)
    assert has(found, "minimum_nights: only")
    assert has(found, "bedrooms: only")


def test_wrong_types_are_reported(table):
    bad = table.copy()
    bad["neighbourhood"] = 7  # numbers where text is expected
    bad["accommodates"] = bad["accommodates"] + 0.5  # fractions where whole numbers are expected
    found = v.validate_table(bad)
    assert has(found, "neighbourhood: values are not of type string")
    assert has(found, "accommodates: values are not of type int")


def test_infinite_values_are_reported(table):
    bad = table.copy()
    bad.loc[0, "dist_metro_km"] = np.inf
    assert has(v.validate_table(bad), "dist_metro_km: contains infinite values")


def test_duplicate_ids_and_a_price_unit_problem_are_reported(table):
    bad = table.copy()
    bad.loc[1, "id"] = bad.loc[0, "id"]
    assert has(v.validate_table(bad), "1 duplicated listing ids")
    cheap = table.assign(price_eur=table["price_eur"] / 100).assign(price_eur=lambda d: d["price_eur"].clip(lower=20))
    assert has(v.validate_table(cheap), "price_eur: median")


def test_too_many_distinct_values_are_reported(table):
    bad = table.copy()
    bad["property_type"] = [f"type {i % 9}" for i in range(len(bad))]  # more than the three types plus "Other"
    assert has(v.validate_table(bad), "property_type: 9 distinct values")


def test_assert_valid_lists_every_anomaly_in_one_error(table):
    bad = table.drop(columns=["district"]).assign(accommodates=9)
    with pytest.raises(v.DataValidationError) as error:
        v.assert_valid(bad)
    message = str(error.value)
    assert "missing column: district" in message and "accommodates: maximum" in message


def test_the_schema_covers_every_column_the_pipeline_writes():
    import json

    df = pd.DataFrame({
        "id": range(10), "price_eur": [100.0] * 10, "neighbourhood_group_cleansed": "Centro",
        "neighbourhood_cleansed": ["A", "B"] * 5, "latitude": 40.4168, "longitude": -3.7038,
        "property_type": "Entire rental unit", "accommodates": 2, "bedrooms": [0.0, 1.0] * 5, "beds": 1.0,
        "bathrooms_text": "1 bath", "minimum_nights": 2.0, "amenities": [json.dumps(["Wifi"])] * 10,
    })
    built = dp.engineer_features(df, pd.Series({"A": 4.7, "B": 4.9}), np.array([[40.4168, -3.7038]]), df)
    assert set(built.columns) == set(v.SCHEMA)  # a new column must be added to the schema on purpose


def test_the_market_index_must_be_a_plausible_nightly_price():
    assert v.assert_market_index(150.6) == 150.6
    for bad in (float("nan"), 0.0, 5000.0):
        with pytest.raises(v.DataValidationError, match="market index"):
            v.assert_market_index(bad)
