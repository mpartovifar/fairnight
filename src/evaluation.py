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

from src.baseline import NeighbourhoodMedian  # noqa: F401  (needed to unpickle the baseline)
from src.training import MODELS_DIR, TEST_PATH, split_xy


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
    inside = (actual >= pred + price_range["lower_residual"]) & (actual <= pred + price_range["upper_residual"])
    frame = pd.DataFrame({
        "all": "all",
        "neighbourhood": test["neighbourhood"].to_numpy(),
        "apartment_type": np.where(test["is_studio"].to_numpy() == 1, "studio", "one-bedroom"),
        "predicted_price_tercile": pd.qcut(pred, 3, labels=["low", "mid", "high"]).astype(str),
        "abs_err": np.abs(err), "err": err, "inside": inside,
    })
    rows = []
    for group_type in ("all", "neighbourhood", "apartment_type", "predicted_price_tercile"):
        for name, part in frame.groupby(group_type):
            rows.append({"group_type": group_type, "group": name, "n": len(part), "mae_eur": part["abs_err"].mean(),
                         "bias_eur": part["err"].mean(), "range_coverage": part["inside"].mean()})
    return pd.DataFrame(rows)


def main():
    test = pd.read_csv(TEST_PATH)
    X_test, y_test = split_xy(test)
    models = load_models()
    table = evaluate_all(models, X_test, y_test)
    table.to_csv(MODELS_DIR / "test-results.csv", index=False)
    print(table.round(2).to_string(index=False))

    price_range = json.loads((MODELS_DIR / "prediction-range.json").read_text())
    groups = disaggregated_metrics(models[price_range["model"]], test, price_range)
    groups.to_csv(MODELS_DIR / "test-by-group.csv", index=False)
    print()
    print(groups.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
