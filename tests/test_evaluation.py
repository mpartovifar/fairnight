import joblib
import numpy as np
import pandas as pd
import pytest

from src import evaluation as ev
from src import training as tr
from src.baseline import NeighbourhoodMedian


def test_regression_metrics_known_values():
    m = ev.regression_metrics([100, 200], [110, 190])
    assert m["mae_eur"] == pytest.approx(10) and m["rmse_eur"] == pytest.approx(10)
    assert m["r2"] == pytest.approx(0.96) and m["mae_pct_of_median_price"] == pytest.approx(100 * 10 / 150)


def test_bootstrap_interval_contains_the_mae_and_is_reproducible():
    rng = np.random.default_rng(1)
    y = rng.normal(150, 30, 200)
    pred = y + rng.normal(0, 20, 200)
    lo, hi = ev.bootstrap_mae_ci(y, pred)
    assert lo < np.abs(y - pred).mean() < hi and (lo, hi) == ev.bootstrap_mae_ci(y, pred)


def test_evaluate_all_and_load_models_round_trip(table, tmp_path):
    train, test = tr.split_data(table)
    X, y = tr.split_xy(train)
    Xt, yt = tr.split_xy(test)
    fitted = {"baseline-neighbourhood-median": NeighbourhoodMedian().fit(X, y),
              "ridge": tr.model_specs(X)["ridge"][0].fit(X, y)}
    tr.save_models(fitted, pd.DataFrame({"model": ["ridge", "baseline-neighbourhood-median"], "cv_mae": [1.0, 2.0]}),
                   X, y, models_dir=tmp_path)
    models = ev.load_models(tmp_path)
    assert set(models) == {"ridge", "baseline-neighbourhood-median"}
    table_out = ev.evaluate_all(models, Xt, yt)
    assert table_out["mae_eur"].is_monotonic_increasing  # sorted best first
    assert table_out.iloc[0]["model"] == "ridge"
    assert joblib.load(tmp_path / "final-model.pkl") is not None


def test_disaggregated_metrics_groups_add_up(table):
    train, test = tr.split_data(table)
    X, y = tr.split_xy(train)
    model = tr.model_specs(X)["ridge"][0].fit(X, y)
    price_range = {"lower_residual": -20.0, "upper_residual": 20.0}
    out = ev.disaggregated_metrics(model, test, price_range)
    assert set(out["group_type"]) == {"all", "neighbourhood", "apartment_type", "predicted_price_tercile"}
    for group_type, part in out.groupby("group_type"):
        assert part["n"].sum() == len(test), group_type  # every listing falls in exactly one group
    overall = out[out["group_type"] == "all"].iloc[0]
    Xt, yt = tr.split_xy(test)
    assert overall["mae_eur"] == pytest.approx(np.abs(yt - model.predict(Xt)).mean())
    assert out["range_coverage"].between(0, 1).all()
    assert set(out[out["group_type"] == "predicted_price_tercile"]["group"]) == {"low", "mid", "high"}
    assert out["range_width_eur"].eq(40.0).all()  # a fixed band has the same width everywhere


def test_a_conditional_band_is_wider_for_the_expensive_group(table):
    train, test = tr.split_data(table)
    X, y = tr.split_xy(train)
    model = tr.model_specs(X)["ridge"][0].fit(X, y)
    price_range = {"lower_residual": -20.0, "upper_residual": 20.0, "scale_intercept": 5.0, "scale_slope": 0.1,
                   "scale_floor": 1.0, "lower_z": -1.0, "upper_z": 1.0}
    out = ev.disaggregated_metrics(model, test, price_range)
    terciles = out[out["group_type"] == "predicted_price_tercile"].set_index("group")["range_width_eur"]
    assert terciles["low"] < terciles["mid"] < terciles["high"]


def test_wilson_interval_known_values_and_edge_cases():
    lo, hi = ev.wilson_interval(80, 100)
    assert lo == pytest.approx(0.7112, abs=1e-3) and hi == pytest.approx(0.8666, abs=1e-3)
    assert 0 <= ev.wilson_interval(0, 10)[0] <= ev.wilson_interval(0, 10)[1] < 0.35  # stays inside 0-1
    assert ev.wilson_interval(10, 10)[1] == pytest.approx(1.0)
    assert np.isnan(ev.wilson_interval(0, 0)[0])
    small, large = ev.wilson_interval(8, 10), ev.wilson_interval(80, 100)
    assert (small[1] - small[0]) > (large[1] - large[0])  # fewer listings, wider interval


def test_add_interval_columns_describe_the_uncertainty_of_the_coverage():
    groups = pd.DataFrame({"group_type": ["all", "neighbourhood"], "group": ["all", "Tiny"],
                           "n": [100, 5], "range_coverage": [0.85, 0.6]})
    out = ev.add_interval_columns(groups, {"lower_residual": -50.0, "upper_residual": 60.0})
    assert out["n_inside"].tolist() == [85, 3]
    assert (out["coverage_ci_low"] < out["range_coverage"]).all()
    assert (out["range_coverage"] < out["coverage_ci_high"]).all()
    assert out["range_width_eur"].eq(110.0).all()  # the same width for every group
    assert out["small_group"].tolist() == [False, True]  # fewer than 25 test listings
