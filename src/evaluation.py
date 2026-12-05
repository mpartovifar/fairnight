"""Evaluate trained models on data/test and report metrics.

The test set is used once, at the very end. The final model was chosen by
cross-validation on the training data only, before looking at the test set.

Run from the repo root:  python -m src.evaluation
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from src import prediction_range, runinfo
from src.baseline import NeighbourhoodMedian  # noqa: F401  (needed to unpickle the baseline)
from src.training import MODELS_DIR, TEST_PATH, split_xy

MIN_GROUP = 25  # groups with fewer test listings are flagged: their numbers are too noisy to read


def regression_metrics(y_true, y_pred) -> dict:
    return {
        "mae_eur": mean_absolute_error(y_true, y_pred),
        "rmse_eur": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "r2": r2_score(y_true, y_pred),
        "mae_pct_of_median_price": 100 * mean_absolute_error(y_true, y_pred) / float(np.median(y_true)),
    }


def load_models(models_dir: Path = MODELS_DIR) -> dict:
    """Return {model name: fitted estimator} using the index written by training."""
    index = pd.read_csv(models_dir / "cv-results.csv")
    return {row.model: joblib.load(models_dir / row.file) for row in index.itertuples()}


def evaluate_all(models: dict, X_test: pd.DataFrame, y_test: pd.Series) -> pd.DataFrame:
    rows = [{"model": name, **regression_metrics(y_test, m.predict(X_test))} for name, m in models.items()]
    return pd.DataFrame(rows).sort_values("mae_eur").reset_index(drop=True)


def bootstrap_mae_ci(y_true, y_pred, n: int = 2000, seed: int = 42) -> tuple:
    """95% bootstrap interval of the test MAE."""
    rng = np.random.default_rng(seed)
    err = np.abs(np.asarray(y_true) - np.asarray(y_pred))
    means = err[rng.integers(0, len(err), (n, len(err)))].mean(axis=1)
    return tuple(np.quantile(means, [0.025, 0.975]))


def wilson_interval(inside: int, n: int, z: float = 1.96) -> tuple:
    """95% Wilson interval for a share (here: the share of listings inside the range).

    It stays inside 0-1 and behaves well for small groups, unlike the plain normal approximation."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = inside / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def add_interval_columns(groups: pd.DataFrame, price_range: dict) -> pd.DataFrame:
    """Add the uncertainty of the range coverage to a group table.

    n_inside: listings inside the range. coverage_ci_low/high: 95% Wilson interval of the coverage.
    range_width_eur: the mean width of the demo range in the group; it is filled in by the caller when the band
    depends on the predicted price, and is the fixed band width otherwise. small_group: fewer than MIN_GROUP
    test listings, so do not read much into the numbers.
    """
    out = groups.copy()
    out["n_inside"] = (out["range_coverage"] * out["n"]).round().astype(int)
    bounds = [wilson_interval(k, n) for k, n in zip(out["n_inside"], out["n"], strict=True)]
    out["coverage_ci_low"] = [b[0] for b in bounds]
    out["coverage_ci_high"] = [b[1] for b in bounds]
    if "range_width_eur" not in out:
        out["range_width_eur"] = price_range["upper_residual"] - price_range["lower_residual"]
    out["small_group"] = out["n"] < MIN_GROUP
    return out


def disaggregated_metrics(model, test: pd.DataFrame, price_range: dict) -> pd.DataFrame:
    """Test-set results for the whole set and for groups: neighbourhood, apartment type, predicted-price tercile.

    mae_eur is the mean absolute error; bias_eur is mean(actual - predicted), so positive means the model
    under-predicts; range_coverage is the share of listings whose actual price falls inside the demo's range.
    Small groups (see n) give noisy numbers.
    """
    X, y = split_xy(test)
    pred = model.predict(X)
    err = y.to_numpy() - pred
    actual = y.to_numpy()
    low, high = prediction_range.interval(price_range, pred)
    inside = (actual >= low) & (actual <= high)
    frame = pd.DataFrame({
        "all": "all",
        "neighbourhood": test["neighbourhood"].to_numpy(),
        "apartment_type": np.where(test["is_studio"].to_numpy() == 1, "studio", "one-bedroom"),
        "predicted_price_tercile": pd.qcut(pred, 3, labels=["low", "mid", "high"]).astype(str),
        "abs_err": np.abs(err), "err": err, "inside": inside, "width": high - low,
    })
    rows = []
    for group_type in ("all", "neighbourhood", "apartment_type", "predicted_price_tercile"):
        for name, part in frame.groupby(group_type):
            rows.append({"group_type": group_type, "group": name, "n": len(part), "mae_eur": part["abs_err"].mean(),
                         "bias_eur": part["err"].mean(), "range_coverage": part["inside"].mean(),
                         "range_width_eur": part["width"].mean()})
    return add_interval_columns(pd.DataFrame(rows), price_range)


def record_test(models_dir: Path, test_path: Path, table: pd.DataFrame, groups: pd.DataFrame, price_range: dict):
    """Add the test results to the run record written by training."""
    final = price_range["model"]
    row = table.set_index("model")
    overall = groups[groups["group_type"] == "all"].iloc[0]
    return runinfo.update_run_metadata(
        models_dir,
        test={
            "evaluated_utc": runinfo.now_utc(),
            "test_file_sha256": runinfo.file_sha256(test_path),
            "n_test": int(overall["n"]),
            "final_model": final,
            "final_mae_eur": round(float(row.loc[final, "mae_eur"]), 4),
            "baseline_mae_eur": round(float(row.loc["baseline-neighbourhood-median", "mae_eur"]), 4),
            "range_coverage": round(float(overall["range_coverage"]), 4),
            "range_width_eur": round(float(overall["range_width_eur"]), 4),
            "all_models": table.round(4).to_dict("records"),
        },
    )


def main(test_path: Path = TEST_PATH, models_dir: Path = MODELS_DIR):
    test = pd.read_csv(test_path)
    X_test, y_test = split_xy(test)
    models = load_models(models_dir)
    table = evaluate_all(models, X_test, y_test)
    table.to_csv(models_dir / "test-results.csv", index=False)
    print(table.round(2).to_string(index=False))

    price_range = json.loads((models_dir / "prediction-range.json").read_text(encoding="utf-8"))
    groups = disaggregated_metrics(models[price_range["model"]], test, price_range)
    groups.to_csv(models_dir / "test-by-group.csv", index=False)
    record_test(models_dir, test_path, table, groups, price_range)
    print()
    print(groups.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
