"""Spatial generalisation: does the model work in a neighbourhood it has not seen?

Leave-one-neighbourhood-out (LONO): for each neighbourhood, train on all the others and predict the held-out
one. Every listing is then predicted by a model that never saw its neighbourhood. This asks a different
question from the random test split, where every test listing sits in a neighbourhood the model was trained on.

Two reference points make the number readable:
- the same model with an ordinary random 5-fold split (neighbourhoods seen in training), and
- baselines: the median price of the training listings (the best a model without location can do) and, for
  the random split, the median price of the listing's own neighbourhood.

Hyperparameters are fixed to the ones chosen by the main cross-validation (models/cv-results.csv); nothing is
tuned here. That cross-validation did see every neighbourhood, so this is a small optimistic bias, noted in the
model card. The pooled table is all 1,209 listings of the processed table (train and test), not the test split.

Run from the repo root:  python -m src.spatial
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from src import runinfo
from src import training as tr
from src.baseline import NeighbourhoodMedian

MIN_GROUP = 25  # neighbourhoods with fewer listings are shown but flagged: their numbers are too noisy
BOOTSTRAP = 2000
UNKNOWN = "unknown"


def fixed_params(model_name: str, models_dir: Path = tr.MODELS_DIR) -> dict:
    """Hyperparameters chosen by the main cross-validation, as pipeline parameters (model__<name>)."""
    index = pd.read_csv(Path(models_dir) / "cv-results.csv").set_index("model")
    return {f"model__{k}": v for k, v in json.loads(index.loc[model_name, "best_params"]).items()}


def model_factory(model_name: str, params: dict, blind: bool = False):
    """Return make(X) -> unfitted pipeline with fixed parameters.

    blind=True hides the neighbourhood name (every row gets the same value) so the model cannot use it as an
    identifier; location_score, the area's guest rating, stays as a feature."""

    def make(X):
        return tr.model_specs(X)[model_name][0].set_params(**params)

    make.blind = blind
    return make


def _features(df: pd.DataFrame, blind: bool):
    X, y = tr.split_xy(df)
    if blind:
        X = X.assign(neighbourhood=UNKNOWN)
    return X, y


def lono_predictions(df: pd.DataFrame, make, blind: bool = False) -> pd.Series:
    """Predict every listing with a model trained without its neighbourhood."""
    pred = pd.Series(np.nan, index=df.index, dtype=float)
    for area in df["neighbourhood"].unique():
        held_out = df["neighbourhood"] == area
        X_train, y_train = _features(df[~held_out], blind)
        X_test, _ = _features(df[held_out], blind)
        pred[held_out] = make(X_train).fit(X_train, y_train).predict(X_test)
    return pred


def random_cv_predictions(df: pd.DataFrame, make, blind: bool = False) -> pd.Series:
    """Out-of-fold predictions with an ordinary random split: the neighbourhoods are seen in training."""
    pred = pd.Series(np.nan, index=df.index, dtype=float)
    for train_idx, test_idx in tr.cv_splitter().split(df):
        X_train, y_train = _features(df.iloc[train_idx], blind)
        X_test, _ = _features(df.iloc[test_idx], blind)
        pred.iloc[test_idx] = make(X_train).fit(X_train, y_train).predict(X_test)
    return pred


def lono_global_median(df: pd.DataFrame) -> pd.Series:
    """Baseline without location: the median price of all listings outside the held-out neighbourhood."""
    pred = pd.Series(np.nan, index=df.index, dtype=float)
    for area in df["neighbourhood"].unique():
        held_out = df["neighbourhood"] == area
        pred[held_out] = float(df.loc[~held_out, tr.TARGET].median())
    return pred


def random_cv_neighbourhood_median(df: pd.DataFrame) -> pd.Series:
    """The in-scope baseline of the main evaluation, with the same random 5-fold split."""
    pred = pd.Series(np.nan, index=df.index, dtype=float)
    for train_idx, test_idx in tr.cv_splitter().split(df):
        X_train, y_train = _features(df.iloc[train_idx], False)
        X_test, _ = _features(df.iloc[test_idx], False)
        pred.iloc[test_idx] = NeighbourhoodMedian().fit(X_train, y_train).predict(X_test)
    return pred


def bootstrap_mae_interval(abs_err: np.ndarray, n: int = BOOTSTRAP, seed: int = tr.SEED) -> tuple:
    """95% interval of the mean absolute error, resampling listings."""
    rng = np.random.default_rng(seed)
    means = abs_err[rng.integers(0, len(abs_err), (n, len(abs_err)))].mean(axis=1)
    return tuple(np.quantile(means, [0.025, 0.975]))


def cluster_bootstrap_difference(abs_a: np.ndarray, abs_b: np.ndarray, groups: np.ndarray,
                                 n: int = BOOTSTRAP, seed: int = tr.SEED) -> tuple:
    """95% interval of MAE(a) - MAE(b), resampling whole neighbourhoods.

    Errors inside a neighbourhood are correlated, so resampling listings would make the interval too narrow;
    resampling neighbourhoods shows how much the answer depends on which neighbourhoods are in the sample."""
    labels = pd.unique(groups)
    sums_a = np.array([abs_a[groups == g].sum() for g in labels])
    sums_b = np.array([abs_b[groups == g].sum() for g in labels])
    sizes = np.array([(groups == g).sum() for g in labels])
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(labels), (n, len(labels)))
    total = sizes[pick].sum(axis=1)
    diff = sums_a[pick].sum(axis=1) / total - sums_b[pick].sum(axis=1) / total
    return tuple(np.quantile(diff, [0.025, 0.975]))


def summarise(df: pd.DataFrame, predictions: dict) -> tuple:
    """Return (pooled table, per-neighbourhood table, paired comparisons) for the named predictions."""
    y = df[tr.TARGET].to_numpy()
    errors = {name: np.abs(y - p.to_numpy()) for name, p in predictions.items()}
    pooled = []
    for name, err in errors.items():
        lo, hi = bootstrap_mae_interval(err)
        pooled.append({"method": name, "n": len(err), "mae_eur": err.mean(), "ci_low": lo, "ci_high": hi})
    rows = []
    for area in sorted(df["neighbourhood"].unique()):
        mask = (df["neighbourhood"] == area).to_numpy()
        row = {"neighbourhood": area, "n": int(mask.sum()), "small_group": bool(mask.sum() < MIN_GROUP)}
        for name, err in errors.items():
            row[name] = err[mask].mean()
        rows.append(row)
    per_area = pd.DataFrame(rows).sort_values("n", ascending=False).reset_index(drop=True)
    return pd.DataFrame(pooled), per_area, errors


def paired_comparison(errors: dict, groups: np.ndarray, a: str, b: str) -> dict:
    """Is method a better than method b on the same listings? Listing-level Wilcoxon and a neighbourhood bootstrap."""
    err_a, err_b = errors[a], errors[b]
    lo, hi = cluster_bootstrap_difference(err_a, err_b, groups)
    return {"a": a, "b": b, "mae_difference_eur": float(err_a.mean() - err_b.mean()),
            "neighbourhood_bootstrap_ci": [float(lo), float(hi)],
            "wilcoxon_p_a_better": float(stats.wilcoxon(err_b, err_a, alternative="greater").pvalue)}


def main(table_path: Path = tr.TABLE_PATH, models_dir: Path = tr.MODELS_DIR):
    df = tr.load_table(table_path).reset_index(drop=True)
    lgbm = fixed_params("lightgbm", models_dir)
    ridge = fixed_params("ridge", models_dir)
    predictions = {
        "random split: LightGBM": random_cv_predictions(df, model_factory("lightgbm", lgbm)),
        "random split: neighbourhood median": random_cv_neighbourhood_median(df),
        "unseen neighbourhood: LightGBM": lono_predictions(df, model_factory("lightgbm", lgbm)),
        "unseen neighbourhood: LightGBM without neighbourhood name": lono_predictions(
            df, model_factory("lightgbm", lgbm, blind=True), blind=True),
        "unseen neighbourhood: Ridge": lono_predictions(df, model_factory("ridge", ridge)),
        "unseen neighbourhood: median of all other listings": lono_global_median(df),
    }
    pooled, per_area, errors = summarise(df, predictions)
    groups = df["neighbourhood"].to_numpy()
    comparisons = [
        paired_comparison(errors, groups, "unseen neighbourhood: LightGBM",
                          "unseen neighbourhood: median of all other listings"),
        paired_comparison(errors, groups, "unseen neighbourhood: LightGBM", "random split: LightGBM"),
    ]
    pooled.to_csv(Path(models_dir) / "spatial-validation-pooled.csv", index=False)
    per_area.to_csv(Path(models_dir) / "spatial-validation-by-neighbourhood.csv", index=False)
    summary = {
        "what": "leave-one-neighbourhood-out on the processed table (all listings); "
        "hyperparameters fixed, nothing tuned",
        "table_sha256": runinfo.file_sha256(table_path),
        "n_listings": len(df),
        "n_neighbourhoods": int(df["neighbourhood"].nunique()),
        "lightgbm_params": lgbm, "ridge_params": ridge,
        "comparisons": comparisons,
    }
    (Path(models_dir) / "spatial-validation-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(pooled.round(2).to_string(index=False))
    print()
    print(per_area.round(1).to_string(index=False))
    print()
    print(json.dumps(comparisons, indent=2))


if __name__ == "__main__":
    main()
