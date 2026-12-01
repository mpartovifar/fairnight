import json

import numpy as np
import pandas as pd
import pytest

from src import spatial as sp
from src import training as tr

PARAMS = {"n_estimators": 30, "learning_rate": 0.1, "num_leaves": 7, "min_child_samples": 10}


def spy_factory(seen):
    """A model factory that records which neighbourhoods each model is trained on."""

    def make(X):
        seen.append(set(X["neighbourhood"]))
        return tr.model_specs(X)["ridge"][0]

    return make


def test_leave_one_out_never_trains_on_the_held_out_neighbourhood(table):
    seen = []
    pred = sp.lono_predictions(table, spy_factory(seen))
    assert pred.notna().all() and pred.index.equals(table.index)
    assert len(seen) == table["neighbourhood"].nunique()
    everything = set(table["neighbourhood"])
    missing = [everything - trained for trained in seen]
    assert all(len(m) == 1 for m in missing)  # exactly one neighbourhood is absent each time
    assert set().union(*missing) == everything  # and each neighbourhood is held out once


def test_each_listing_is_predicted_by_a_model_that_did_not_see_its_neighbourhood(table):
    """A rule that only exists inside one neighbourhood cannot be learned by a model that never saw it."""
    df = table.copy()
    df.loc[df["neighbourhood"] == "Alpha", tr.TARGET] += 500  # Alpha is far more expensive than the rest
    pred = sp.lono_predictions(df, sp.model_factory("ridge", {"model__alpha": 1.0}))
    alpha = (df["neighbourhood"] == "Alpha").to_numpy()
    assert pred[alpha].mean() < df.loc[alpha, tr.TARGET].mean() - 300  # the +500 was never seen
    assert abs(pred[~alpha].mean() - df.loc[~alpha, tr.TARGET].mean()) < 120


def test_blind_models_cannot_see_the_neighbourhood_name(table):
    X, _ = sp._features(table, blind=True)
    assert X["neighbourhood"].unique().tolist() == [sp.UNKNOWN]
    X_open, _ = sp._features(table, blind=False)
    assert set(X_open["neighbourhood"]) == set(table["neighbourhood"])


def test_random_cv_predictions_cover_every_listing_once(table):
    pred = sp.random_cv_predictions(table, spy_factory([]))
    assert pred.notna().all() and len(pred) == len(table)
    base = sp.random_cv_neighbourhood_median(table)
    assert base.notna().all()


def test_the_global_median_baseline_ignores_the_held_out_neighbourhood(table):
    pred = sp.lono_global_median(table)
    for area in table["neighbourhood"].unique():
        inside = table["neighbourhood"] == area
        assert pred[inside].nunique() == 1
        assert pred[inside].iloc[0] == pytest.approx(table.loc[~inside, tr.TARGET].median())


def test_bootstrap_interval_contains_the_estimate_and_repeats():
    err = np.abs(np.random.default_rng(0).normal(30, 10, 300))
    lo, hi = sp.bootstrap_mae_interval(err)
    assert lo < err.mean() < hi and (lo, hi) == sp.bootstrap_mae_interval(err)


def test_cluster_bootstrap_difference_is_zero_for_equal_methods_and_positive_for_a_worse_one():
    groups = np.repeat(["a", "b", "c", "d"], 25)
    err = np.abs(np.random.default_rng(1).normal(30, 8, 100))
    assert sp.cluster_bootstrap_difference(err, err, groups) == (0.0, 0.0)
    lo, hi = sp.cluster_bootstrap_difference(err + 5, err, groups)
    assert lo == pytest.approx(5) and hi == pytest.approx(5)  # a constant gap in every neighbourhood


def test_summarise_gives_one_row_per_neighbourhood_and_flags_small_ones(table):
    df = table.copy()
    df.loc[df.index[:3], "neighbourhood"] = "Tiny"
    preds = {"model": sp.lono_predictions(df, spy_factory([])), "median": sp.lono_global_median(df)}
    pooled, per_area, errors = sp.summarise(df, preds)
    assert set(pooled["method"]) == {"model", "median"} and (pooled["n"] == len(df)).all()
    assert (pooled["ci_low"] < pooled["mae_eur"]).all() and (pooled["mae_eur"] < pooled["ci_high"]).all()
    assert set(per_area["neighbourhood"]) == set(df["neighbourhood"])
    assert per_area.set_index("neighbourhood").loc["Tiny", "small_group"]
    assert per_area["n"].sum() == len(df) and set(errors) == {"model", "median"}


def test_fixed_params_come_from_the_cross_validation_results(tmp_path):
    pd.DataFrame({"model": ["lightgbm"], "best_params": [json.dumps({"num_leaves": 15, "learning_rate": 0.03})]}
                 ).to_csv(tmp_path / "cv-results.csv", index=False)
    assert sp.fixed_params("lightgbm", tmp_path) == {"model__num_leaves": 15, "model__learning_rate": 0.03}


def test_main_writes_the_tables_and_the_model_beats_a_location_free_baseline(table, tmp_path):
    table_path = tmp_path / "listings-clean.csv"
    table.to_csv(table_path, index=False)
    models = tmp_path / "models"
    models.mkdir()
    pd.DataFrame({
        "model": ["lightgbm", "ridge"],
        "best_params": [json.dumps(PARAMS), json.dumps({"alpha": 1.0})],
    }).to_csv(models / "cv-results.csv", index=False)

    sp.main(table_path, models)

    pooled = pd.read_csv(models / "spatial-validation-pooled.csv").set_index("method")
    assert len(pooled) == 6 and np.isfinite(pooled["mae_eur"]).all()
    # on synthetic data the price depends on amenities, not on the neighbourhood, so transfer works
    assert pooled.loc["unseen neighbourhood: LightGBM", "mae_eur"] < pooled.loc[
        "unseen neighbourhood: median of all other listings", "mae_eur"]
    by_area = pd.read_csv(models / "spatial-validation-by-neighbourhood.csv")
    assert set(by_area["neighbourhood"]) == set(table["neighbourhood"])
    summary = json.loads((models / "spatial-validation-summary.json").read_text(encoding="utf-8"))
    assert summary["n_listings"] == len(table) and summary["n_neighbourhoods"] == 3
    assert summary["comparisons"][0]["mae_difference_eur"] < 0
