"""Temporal generalisation: how do accuracy and the typical range hold up when the market changes?

The headline test is a random 20% of one snapshot (September 2026). This module uses other Inside Airbnb
Madrid snapshots, built with the same filters and features, and asks two questions:

1. Frozen model: the final model, trained on the September 2026 training split, predicts the listings of an
   earlier snapshot with no refit. Listings that were in its training data are left out.
2. Forward in time: the same model type with fixed hyperparameters is trained on an earlier snapshot and
   predicts the September 2026 listings.

For each scenario two groups of listings are scored: listings the model did not see in training, and the
brand-new ones that were not in the training snapshot at all (the case of a new host).

Hyperparameters are fixed to the ones from the main cross-validation; nothing is tuned here. The price in
this data is a quote for a stay that starts around the snapshot date, so the price level moves with the
season and events. The table therefore reports the mean error (the level shift) next to the error after
removing that shift ("recentred"), which is a diagnostic: it uses the test prices.

The December 2025 file was left out: its price column is empty in every row, so it cannot be scored.

Run from the repo root:  python -m src.temporal
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy import stats

from src import data_processing as dp
from src import evaluation as ev
from src import runinfo
from src import spatial as sp
from src import training as tr
from src.baseline import NeighbourhoodMedian
from src.validation import assert_valid

SNAPSHOT_DIR = Path("data/raw/snapshots")
DEFAULT_SNAPSHOTS = [{"name": "2026-06-20", "path": SNAPSHOT_DIR / "2026-06-20" / "listings.csv.gz"}]
CURRENT = "2026-09-17"


def build_table(listings_path, location_score, metro_path=dp.METRO_PATH) -> pd.DataFrame:
    """One snapshot's raw listings -> the modelling table, with the same filters and features as the main run."""
    raw = pd.read_csv(listings_path, low_memory=False)
    segment = dp.select_segment(raw, log=lambda message: None)
    return assert_valid(dp.engineer_features(segment, location_score, dp.load_metro(metro_path), raw))


def score(y, pred, baseline_pred, price_range: dict) -> dict:
    """Accuracy, level shift and range coverage of one set of predictions, with intervals."""
    y, pred, baseline_pred = (np.asarray(v, dtype=float) for v in (y, pred, baseline_pred))
    err = y - pred
    abs_err, base_err = np.abs(err), np.abs(y - baseline_pred)
    lo, hi = ev.bootstrap_mae_ci(y, pred)
    inside = (y >= pred + price_range["lower_residual"]) & (y <= pred + price_range["upper_residual"])
    cov_lo, cov_hi = ev.wilson_interval(int(inside.sum()), len(y))
    return {
        "n": len(y), "median_price_eur": float(np.median(y)),
        "model_mae_eur": abs_err.mean(), "model_mae_ci_low": lo, "model_mae_ci_high": hi,
        "baseline_mae_eur": base_err.mean(),
        "mean_error_eur": err.mean(),  # actual - predicted: negative means the model over-predicts
        "recentred_mae_eur": np.abs(err - err.mean()).mean(),
        "spearman": float(stats.spearmanr(pred, y)[0]) if len(y) > 2 else float("nan"),
        "range_coverage": float(inside.mean()), "coverage_ci_low": cov_lo, "coverage_ci_high": cov_hi,
        "wilcoxon_p_model_better": float(stats.wilcoxon(base_err, abs_err, alternative="greater").pvalue)
        if len(y) > 5 and np.any(base_err != abs_err) else float("nan"),
    }


def frozen_scenarios(final, baseline, price_range, train_ids, current_ids, target: pd.DataFrame, name: str):
    """The frozen September model against another snapshot, for unseen and for brand-new listings."""
    rows = []
    groups = {
        "listings not in the model's training data": ~target["id"].isin(train_ids),
        "brand-new listings (not in the September table)": ~target["id"].isin(current_ids),
    }
    for label, mask in groups.items():
        part = target[mask]
        if part.empty:
            continue  # e.g. no brand-new listings
        X, y = tr.split_xy(part)
        rows.append({"scenario": f"frozen September 2026 model on {name}", "listings": label,
                     **score(y, final.predict(X), baseline.predict(X), price_range)})
    return rows


def forward_scenarios(model_name: str, params: dict, early: pd.DataFrame, current: pd.DataFrame, name: str):
    """Train on an earlier snapshot (fixed hyperparameters) and predict the September 2026 listings."""
    X_early, y_early = tr.split_xy(early)
    make = sp.model_factory(model_name, params)
    model = make(X_early).fit(X_early, y_early)
    baseline = NeighbourhoodMedian().fit(X_early, y_early)
    price_range = tr.estimate_range(make(X_early), X_early, y_early)
    rows = []
    groups = {
        "all September listings (some were also in the earlier snapshot)": pd.Series(True, index=current.index),
        f"listings not in the {name} snapshot": ~current["id"].isin(early["id"]),
    }
    for label, mask in groups.items():
        part = current[mask]
        if part.empty:
            continue
        X, y = tr.split_xy(part)
        rows.append({"scenario": f"trained on {name}, tested on September 2026", "listings": label,
                     **score(y, model.predict(X), baseline.predict(X), price_range)})
    return rows


def within_snapshot_reference(model_name: str, params: dict, table: pd.DataFrame, name: str) -> dict:
    """Context: the error of the same model type with an ordinary random 5-fold split inside one snapshot."""
    pred = sp.random_cv_predictions(table.reset_index(drop=True), sp.model_factory(model_name, params))
    base = sp.random_cv_neighbourhood_median(table.reset_index(drop=True))
    y = table[tr.TARGET].to_numpy()
    lo, hi = ev.bootstrap_mae_ci(y, pred.to_numpy())
    return {"scenario": f"reference: random 5-fold split inside {name}", "listings": "all listings of the snapshot",
            "n": len(y),
            "median_price_eur": float(np.median(y)), "model_mae_eur": float(np.abs(y - pred).mean()),
            "model_mae_ci_low": lo, "model_mae_ci_high": hi,
            "baseline_mae_eur": float(np.abs(y - base).mean())}


def main(
    models_dir: Path = tr.MODELS_DIR,
    table_path: Path = tr.TABLE_PATH,
    current_raw: Path = dp.RAW_PATH,
    metro_path: Path = dp.METRO_PATH,
    snapshots: list | None = None,
):
    snapshots = DEFAULT_SNAPSHOTS if snapshots is None else snapshots
    models_dir = Path(models_dir)
    current = tr.load_table(table_path)
    train, _ = tr.split_data(current)  # the same seed as the main run: the exact training listings
    train_ids, current_ids = set(train["id"]), set(current["id"])
    # the frozen model keeps the location scores it was trained with (September 2026), so only prices drift
    location_score = dp.neighbourhood_location_score(pd.read_csv(current_raw, low_memory=False))

    index = pd.read_csv(models_dir / "cv-results.csv").set_index("model")
    price_range = json.loads((models_dir / "prediction-range.json").read_text(encoding="utf-8"))
    final = joblib.load(models_dir / index.loc[price_range["model"], "file"])
    baseline = joblib.load(models_dir / index.loc["baseline-neighbourhood-median", "file"])
    model_name = price_range["model"]
    params = sp.fixed_params(model_name, models_dir)

    rows, tables = [], {}
    for snap in snapshots:
        table = build_table(snap["path"], location_score, metro_path)
        tables[snap["name"]] = table
        rows += frozen_scenarios(final, baseline, price_range, train_ids, current_ids, table, snap["name"])
        rows += forward_scenarios(model_name, params, table, current, snap["name"])
        rows.append(within_snapshot_reference(model_name, params, table, snap["name"]))
    rows.append(within_snapshot_reference(model_name, params, current, CURRENT))

    result = pd.DataFrame(rows)
    result.to_csv(models_dir / "temporal-validation.csv", index=False)
    summary = {
        "what": "frozen-model and forward-in-time checks against another Madrid snapshot; "
        "hyperparameters fixed, nothing tuned",
        "current_snapshot": CURRENT,
        "snapshots": [{"name": s["name"], "file_sha256": runinfo.file_sha256(s["path"]),
                       "listings_after_filters": len(tables[s["name"]])}
                      for s in snapshots],
        "frozen_range_eur": [price_range["lower_residual"], price_range["upper_residual"]],
        "model": model_name, "model_params": params,
    }
    (models_dir / "temporal-validation-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    pd.set_option("display.width", 250, "display.max_columns", 30)
    show = ["scenario", "listings", "n", "median_price_eur", "model_mae_eur", "baseline_mae_eur", "mean_error_eur",
            "recentred_mae_eur", "spearman", "range_coverage"]
    print(result[show].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
