import json

import numpy as np
import pandas as pd
import pytest

from src import data_processing as dp
from src import temporal as tm
from src import training as tr
from src.baseline import NeighbourhoodMedian
from tests.conftest import make_raw_snapshot

SHIFT = 30.0  # EUR added to every price of the second synthetic snapshot
PRICE_RANGE = {"lower_residual": -20.0, "upper_residual": 20.0}


def test_score_reports_accuracy_level_shift_and_coverage():
    y = np.array([100.0, 150.0, 200.0])
    out = tm.score(y, y - 30, y - 50, PRICE_RANGE)  # the model is 30 EUR too low everywhere
    assert out["n"] == 3 and out["model_mae_eur"] == pytest.approx(30)
    assert out["mean_error_eur"] == pytest.approx(30)  # actual minus predicted: the model under-predicts
    assert out["recentred_mae_eur"] == pytest.approx(0)  # a constant shift is all there is
    assert out["baseline_mae_eur"] == pytest.approx(50)
    assert out["range_coverage"] == 0.0 and out["spearman"] == pytest.approx(1.0)
    ok = tm.score(y, y + np.array([5, -5, 10]), y, PRICE_RANGE)
    assert ok["range_coverage"] == 1.0 and ok["coverage_ci_low"] < 1.0 <= ok["coverage_ci_high"]


@pytest.fixture
def snapshots(tmp_path):
    """Two synthetic snapshots of the same listings; the second has every price raised by SHIFT."""
    first, _, metro = make_raw_snapshot()
    (tmp_path / "metro.json").write_text(json.dumps(metro), encoding="utf-8")
    second = first.copy()
    second["price"] = [f"${float(str(p).strip('$')) + SHIFT:.2f}" for p in first["price"]]
    paths = {"first": tmp_path / "first.csv.gz", "second": tmp_path / "second.csv.gz", "metro": tmp_path / "metro.json"}
    first.to_csv(paths["first"], index=False)
    second.to_csv(paths["second"], index=False)
    return paths


def tables(snapshots):
    score = dp.neighbourhood_location_score(pd.read_csv(snapshots["first"]))
    return (tm.build_table(snapshots["first"], score, snapshots["metro"]),
            tm.build_table(snapshots["second"], score, snapshots["metro"]))


def test_build_table_has_the_columns_of_the_main_table(snapshots):
    first, second = tables(snapshots)
    assert len(first) >= 500 and first.columns.tolist() == second.columns.tolist()
    assert set(tr.split_xy(first)[0].columns) == set(tr.split_xy(second)[0].columns)
    # the same listings with prices raised by the shift (the clipping at 300 EUR can cap a few)
    diff = (second[tr.TARGET].to_numpy() - first[tr.TARGET].to_numpy()).round(2)
    assert np.median(diff) == SHIFT


def test_a_frozen_model_shows_the_price_level_shift_and_loses_range_coverage(snapshots):
    first, second = tables(snapshots)
    train, _ = tr.split_data(first)
    X, y = tr.split_xy(train)
    final = tr.model_specs(X)["ridge"][0].fit(X, y)
    baseline = NeighbourhoodMedian().fit(X, y)
    price_range = tr.estimate_range(tr.model_specs(X)["ridge"][0], X, y)
    train_ids = set(train["id"])

    rows = tm.frozen_scenarios(final, baseline, price_range, train_ids, set(first["id"]), second, "synthetic")
    assert len(rows) == 1  # every listing exists in both snapshots, so there are no brand-new ones to score
    unseen = rows[0]
    assert unseen["n"] == len(second) - len(train_ids)  # listings the model was trained on are left out
    assert unseen["mean_error_eur"] == pytest.approx(SHIFT, abs=8)  # the shift is found
    assert unseen["recentred_mae_eur"] < unseen["model_mae_eur"]
    same = tm.frozen_scenarios(final, baseline, price_range, train_ids, set(first["id"]), first, "same")[0]
    assert unseen["range_coverage"] < same["range_coverage"]  # the fixed range stops covering after a shift


def test_forward_scenarios_train_on_the_earlier_snapshot_and_exclude_its_listings(snapshots):
    first, second = tables(snapshots)
    params = {"model__alpha": 1.0}
    reduced = first.iloc[:300]  # the later snapshot has listings the earlier one never had
    all_rows, new_rows = tm.forward_scenarios("ridge", params, reduced, second, "synthetic")
    assert all_rows["n"] == len(second)
    assert new_rows["n"] == int((~second["id"].isin(reduced["id"])).sum()) and new_rows["n"] > 0
    assert all_rows["mean_error_eur"] == pytest.approx(SHIFT, abs=8)  # trained on lower prices, tested on higher
    ref = tm.within_snapshot_reference("ridge", params, reduced, "synthetic")
    assert np.isfinite(ref["model_mae_eur"]) and np.isfinite(ref["baseline_mae_eur"])


def test_main_writes_the_table_and_the_summary(raw_snapshot, snapshots, fast_models):
    dp.main(raw_path=raw_snapshot["raw"], out_path=raw_snapshot["processed"], metro_path=raw_snapshot["metro"])
    models = raw_snapshot["root"] / "models"
    tr.main(table_path=raw_snapshot["processed"], train_path=raw_snapshot["root"] / "train.csv",
            test_path=raw_snapshot["root"] / "test.csv", models_dir=models)

    tm.main(models_dir=models, table_path=raw_snapshot["processed"], current_raw=raw_snapshot["raw"],
            metro_path=raw_snapshot["metro"], snapshots=[{"name": "shifted", "path": snapshots["second"]}])

    result = pd.read_csv(models / "temporal-validation.csv")
    assert len(result) == 4  # frozen, forward and two references (no brand-new listings in the synthetic data)
    frozen = result[result["scenario"].str.startswith("frozen")].iloc[0]
    assert frozen["mean_error_eur"] > 15 and frozen["range_coverage"] < 0.8  # the shift is visible
    summary = json.loads((models / "temporal-validation-summary.json").read_text(encoding="utf-8"))
    assert summary["current_snapshot"] == tm.CURRENT and summary["snapshots"][0]["file_sha256"]


def test_score_adds_level_adjusted_columns_that_remove_a_pure_level_shift():
    y = np.array([120.0, 180.0, 240.0])
    pred = np.array([100.0, 150.0, 200.0])  # 20% too low everywhere: a level shift
    out = tm.score(y, pred, pred, PRICE_RANGE, scale=1.2)
    assert out["mean_error_eur"] == pytest.approx(30)
    assert out["level_scale"] == 1.2
    assert out["adj_model_mae_eur"] == pytest.approx(0, abs=1e-9)  # rescaling by the index ratio fixes it
    assert out["adj_mean_error_eur"] == pytest.approx(0, abs=1e-9)
    assert out["adj_range_coverage"] == 1.0 > out["range_coverage"]  # the range moves with the prediction
    plain = tm.score(y, pred, pred, PRICE_RANGE)  # default scale: the adj_ columns equal the plain ones
    assert plain["adj_model_mae_eur"] == pytest.approx(plain["model_mae_eur"]) and plain["level_scale"] == 1.0


def test_the_snapshot_schema_tolerates_blank_bedrooms_but_not_other_gaps(snapshots):
    first, _ = tables(snapshots)
    blank = first.copy()
    blank.loc[blank.index[: int(len(blank) * 0.2)], "bedrooms"] = np.nan  # studios left blank, as in June 2026
    assert tm.snapshot_anomalies(blank) == []
    blank.loc[blank.index[: int(len(blank) * 0.5)], "location_score"] = np.nan
    assert tm.snapshot_anomalies(blank)


def test_main_also_reports_level_adjusted_scores_and_the_blank_shares(raw_snapshot, snapshots, fast_models):
    dp.main(raw_path=raw_snapshot["raw"], out_path=raw_snapshot["processed"], metro_path=raw_snapshot["metro"])
    models = raw_snapshot["root"] / "models"
    tr.main(table_path=raw_snapshot["processed"], train_path=raw_snapshot["root"] / "train.csv",
            test_path=raw_snapshot["root"] / "test.csv", models_dir=models)
    tm.main(models_dir=models, table_path=raw_snapshot["processed"], current_raw=raw_snapshot["raw"],
            metro_path=raw_snapshot["metro"], snapshots=[{"name": "shifted", "path": snapshots["second"]}])

    result = pd.read_csv(models / "temporal-validation.csv")
    frozen = result[result["scenario"].str.startswith("frozen")].iloc[0]
    assert frozen["level_scale"] > 1.1  # the shifted snapshot has a higher price level
    assert abs(frozen["adj_mean_error_eur"]) < abs(frozen["mean_error_eur"])  # the adjustment removes part of the bias
    summary = json.loads((models / "temporal-validation-summary.json").read_text(encoding="utf-8"))
    assert summary["market_index_eur"]["shifted"] > summary["market_index_eur"][tm.CURRENT]
    assert set(summary["snapshots"][0]["share_blank"]) == {"bedrooms", "beds", "bathrooms", "minimum_nights"}
