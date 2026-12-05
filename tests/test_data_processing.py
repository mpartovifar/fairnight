import json

import numpy as np
import pandas as pd
import pytest

from src import data_processing as dp


def test_parse_price():
    out = dp.parse_price(pd.Series(["$1,200.00", "$95.50", None, "n/a"]))
    assert out.iloc[0] == 1200.0 and out.iloc[1] == 95.5
    assert out.iloc[2:].isna().all()


def test_parse_bathrooms():
    out = dp.parse_bathrooms(pd.Series(["1 bath", "1.5 baths", "Half-bath", "0 baths", "2 shared baths", None]))
    assert out.iloc[:5].tolist() == [1.0, 1.5, 0.5, 0.0, 2.0]
    assert np.isnan(out.iloc[5])


def test_haversine_known_distances():
    assert dp.haversine_km(*dp.SOL) == pytest.approx(0, abs=1e-9)
    assert dp.haversine_km(0, 1, 0, 0) == pytest.approx(111.19, abs=0.1)  # one degree of longitude at the equator


def test_nearest_km_picks_the_closest_point():
    points = np.array([[0.0, 0.0], [0.0, 1.0]])
    out = dp.nearest_km([0.0, 0.0], [0.1, 0.9], points)
    assert out == pytest.approx([dp.haversine_km(0, 0.1, 0, 0), dp.haversine_km(0, 0.9, 0, 1)], abs=1e-6)


def test_listing_density_excludes_the_listing_itself():
    lat = [40.0, 40.0, 40.0, 41.0]
    lon = [-3.0, -3.0, -3.0, -3.0]
    assert dp.listing_density(lat[:1], lon[:1], lat, lon).tolist() == [2]  # two neighbours within 250 m
    assert dp.listing_density(lat[3:], lon[3:], lat, lon).tolist() == [0]


def test_load_metro(tmp_path):
    path = tmp_path / "stations.json"
    path.write_text(json.dumps({"elements": [{"lat": 40.4, "lon": -3.7}, {"id": 5}, {"lat": 40.5, "lon": -3.6}]}))
    assert dp.load_metro(path).tolist() == [[40.4, -3.7], [40.5, -3.6]]  # entries without coordinates are skipped


def test_select_segment_keeps_only_the_right_listings(raw):
    log = []
    out = dp.select_segment(raw, log=log.append)
    assert sorted(out["id"]) == [1, 13]
    assert out["price_eur"].between(dp.PRICE_MIN, dp.PRICE_MAX).all()
    assert any("central" in line for line in log) and "raw listings: 14" in log[0]


def test_select_segment_rating_threshold_is_a_parameter(raw):
    assert sorted(dp.select_segment(raw, log=lambda m: None, min_rating=3.0)["id"]) == [1, 10, 13]


def test_select_segment_radius_and_size_limits_are_parameters(raw):
    quiet = {"log": lambda m: None}
    assert sorted(dp.select_segment(raw, max_dist_km=None, **quiet)["id"]) == [1, 12, 13]  # id 12 is far away
    assert sorted(dp.select_segment(raw, max_guests=4, **quiet)["id"]) == [1, 3, 13]
    assert sorted(dp.select_segment(raw, max_bedrooms=2, **quiet)["id"]) == [1, 4, 13]
    assert sorted(dp.select_segment(raw, max_guests=None, max_bedrooms=None, **quiet)["id"]) == [1, 3, 4, 13]
    assert sorted(dp.select_segment(raw, **quiet)["id"]) == [1, 13]  # the defaults are the project's segment


def test_neighbourhood_location_score_falls_back_to_the_district_mean():
    def row(nb, score):
        return {"neighbourhood_cleansed": nb, "neighbourhood_group_cleansed": "D1", "review_scores_location": score}

    rows = [row("Big", 4.9)] * 12 + [row("Small", 4.0)] * 3
    score = dp.neighbourhood_location_score(pd.DataFrame(rows), min_listings=10)
    assert score["Big"] == pytest.approx(4.9)
    assert score["Small"] == pytest.approx((12 * 4.9 + 3 * 4.0) / 15, abs=1e-3)  # too few ratings: district mean


def test_aggregate_reviews(tmp_path):
    path = tmp_path / "reviews.csv.gz"
    pd.DataFrame({"listing_id": [1, 1, 1, 2],
                  "date": ["2026-01-01", "2025-01-01", "2024-01-01", "2020-05-05"]}).to_csv(path, index=False)
    out = dp.aggregate_reviews(path, snapshot="2026-09-17").set_index("listing_id")
    assert out.loc[1, "reviews_total"] == 3 and out.loc[1, "reviews_last_12m"] == 1
    assert out.loc[2, "reviews_total"] == 1 and out.loc[2, "reviews_last_12m"] == 0
    assert out.loc[1, "last_review"] == pd.Timestamp("2026-01-01")


def test_engineer_features_builds_the_model_table():
    n = 10
    types = ["Entire rental unit"] * 4 + ["Entire loft"] * 3 + ["Entire condo"] * 2 + ["Hut"]  # Hut is rare
    df = pd.DataFrame({
        "id": range(n), "price_eur": [100.0] * n,
        "neighbourhood_group_cleansed": "Centro", "neighbourhood_cleansed": ["A", "B"] * (n // 2),
        "latitude": 40.4168, "longitude": -3.7038, "property_type": types,
        "accommodates": 2, "bedrooms": [0.0, 1.0] * (n // 2), "beds": 1.0,
        "bathrooms_text": ["1 bath", "1.5 baths"] * (n // 2), "minimum_nights": 2.0,
        "amenities": [json.dumps(["Wifi", "Dishwasher", "Pool"])] * n,
    })
    out = dp.engineer_features(df, pd.Series({"A": 4.7, "B": 4.9}), np.array([[40.4168, -3.7038]]), df)
    assert len(out) == n and out["is_studio"].tolist() == [1, 0] * (n // 2)
    assert out["bathrooms"].tolist() == [1.0, 1.5] * (n // 2)
    assert out["location_score"].tolist() == [4.7, 4.9] * (n // 2)
    assert out["has_wifi"].eq(1).all() and out["has_dishwasher"].eq(1).all() and out["has_elevator"].eq(0).all()
    assert out["amenities_count"].eq(3).all()
    assert out["dist_center_km"].eq(0).all() and out["dist_metro_km"].eq(0).all()
    assert out["property_type"].iloc[-1] == "Other"  # the rare type is grouped
    assert set(out["property_type"]) == {"Entire rental unit", "Entire loft", "Entire condo", "Other"}
    assert all(f"has_{k}" in out.columns for k in dp.KEY_AMENITIES)


def test_market_index_is_the_median_price_of_all_small_entire_homes(raw):
    # 8 of the 14 rows pass the index filters; the central, rating and activity filters of the model table are
    # not part of the index, so ids 9 to 12 and the duplicate id count too. All of them are quoted at 150 EUR.
    index, n = dp.market_index(raw)
    assert index == pytest.approx(150.0) and n == 8
    cheaper = raw.assign(price=["$100.00"] * len(raw))
    assert dp.market_index(cheaper)[0] == pytest.approx(100.0)  # follows the price level of the file


def test_market_index_ignores_private_rooms_big_homes_long_quotes_and_odd_prices(raw):
    only_excluded = raw[raw["id"].isin([2, 3, 5, 6, 7, 8])]
    assert dp.market_index(only_excluded)[1] == 0


def test_rescale_moves_prices_and_ranges_by_the_ratio_of_the_indices():
    assert dp.rescale([100.0, 150.0], 150.0, 180.0).tolist() == pytest.approx([120.0, 180.0])
    low, high = dp.rescale([-50.0, 60.0], 150.0, 120.0)
    assert (low, high) == pytest.approx((-40.0, 48.0))  # a lower price level also narrows the range
    assert dp.rescale(100.0, 150.0, 150.0) == pytest.approx(100.0)


def test_main_writes_the_market_index_next_to_the_table(raw_snapshot):
    dp.main(raw_path=raw_snapshot["raw"], out_path=raw_snapshot["processed"], metro_path=raw_snapshot["metro"])
    info = json.loads((raw_snapshot["processed"].parent / dp.MARKET_INDEX_NAME).read_text(encoding="utf-8"))
    assert info["snapshot"] == dp.SNAPSHOT_DATE and info["listings"] > 500
    assert 100 < info["market_index_eur"] < 180  # the synthetic prices are centred on about 140 EUR
