"""Train models on data/processed, save them to models/, and write data/train and data/test.

Run from the repo root:  python -m src.training
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import silhouette_score
from sklearn.model_selection import GridSearchCV, KFold, cross_val_predict, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor

from src import artifacts, prediction_range, runinfo
from src.baseline import NeighbourhoodMedian
from src.data_processing import MARKET_INDEX_NAME, SNAPSHOT_DATE
from src.validation import assert_valid

SEED = 42
TEST_SIZE = 0.2
CV_FOLDS = 5
TARGET = "price_eur"
CATEGORICAL = ["neighbourhood", "property_type"]
# Features NOT used by the model:
# - `district`: 98% of the central core is the Centro district, so it carries no signal.
# - exact coordinates, distances and listing density: the demo only knows the neighbourhood, so the
#   model uses neighbourhood-level location (neighbourhood + location_score). CV MAE barely changes
#   (36.07 -> 36.38 EUR, noise is ~2.2 EUR) and training matches what the app can provide.
# - `amenities_count`: a host cannot give it precisely and it adds almost nothing.
DROP = [
    "id", TARGET, "district",
    "latitude", "longitude", "dist_center_km", "dist_metro_km", "dist_landmark_km", "listing_density",
    "amenities_count",
]

TABLE_PATH = Path("data/processed/listings-clean.csv")
TRAIN_PATH = Path("data/train/train.csv")
TEST_PATH = Path("data/test/test.csv")
MODELS_DIR = Path("models")
RANGE_QUANTILES = (0.10, 0.90)  # 80% typical range shown in the demo
APP_MIN_LISTINGS = 100  # neighbourhoods offered in the demo need at least this many training listings


def load_table(path: Path = TABLE_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


def split_xy(df: pd.DataFrame):
    X = df.drop(columns=DROP)
    return X, df[TARGET]


def split_data(df: pd.DataFrame, seed: int = SEED, test_size: float = TEST_SIZE):
    """Random train/test split; the test set stays untouched until the final evaluation."""
    return train_test_split(df, test_size=test_size, random_state=seed)


def cv_splitter() -> KFold:
    return KFold(n_splits=CV_FOLDS, shuffle=True, random_state=SEED)


def build_preprocessor(X: pd.DataFrame, scale: bool) -> ColumnTransformer:
    """Imputation (and optional scaling) fitted inside the pipeline, so CV never leaks."""
    numeric = [c for c in X.columns if c not in CATEGORICAL]
    num_steps = [("impute", SimpleImputer(strategy="median"))]
    if scale:
        num_steps.append(("scale", StandardScaler()))
    return ColumnTransformer(
        [
            ("num", Pipeline(num_steps), numeric),
            (
                "cat",
                Pipeline(
                    [
                        ("impute", SimpleImputer(strategy="most_frequent")),
                        ("onehot", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                CATEGORICAL,
            ),
        ]
    )


def model_specs(X: pd.DataFrame) -> dict:
    """name -> (pipeline, parameter grid). Six supervised models."""

    def pipe(model, scale=False):
        return Pipeline([("prep", build_preprocessor(X, scale)), ("model", model)])

    return {
        "ridge": (pipe(Ridge(), scale=True), {"model__alpha": [0.1, 1, 10, 100]}),
        "knn": (
            pipe(KNeighborsRegressor(), scale=True),
            {"model__n_neighbors": [5, 10, 20, 30], "model__weights": ["uniform", "distance"]},
        ),
        "random-forest": (
            pipe(RandomForestRegressor(n_estimators=300, random_state=SEED, n_jobs=1)),
            {"model__max_depth": [None, 8, 16], "model__min_samples_leaf": [1, 3, 5]},
        ),
        "gradient-boosting": (
            pipe(GradientBoostingRegressor(random_state=SEED)),
            {
                "model__n_estimators": [200, 400],
                "model__learning_rate": [0.03, 0.1],
                "model__max_depth": [2, 3],
            },
        ),
        "xgboost": (
            pipe(XGBRegressor(random_state=SEED, n_jobs=1)),
            {
                "model__n_estimators": [200, 400],
                "model__learning_rate": [0.03, 0.1],
                "model__max_depth": [2, 4],
            },
        ),
        "lightgbm": (
            pipe(LGBMRegressor(random_state=SEED, n_jobs=1, verbose=-1)),
            {
                "model__n_estimators": [200, 400],
                "model__learning_rate": [0.03, 0.1],
                "model__num_leaves": [7, 15],
                "model__min_child_samples": [10, 20],
            },
        ),
    }


def ci95(scores: np.ndarray) -> tuple:
    """Approximate 95% interval of the fold scores (folds are not fully independent)."""
    m, se = scores.mean(), stats.sem(scores)
    lo, hi = stats.t.interval(0.95, len(scores) - 1, loc=m, scale=se)
    return lo, hi


def fit_all(X_train: pd.DataFrame, y_train: pd.Series, log=print):
    """Baseline CV score plus a GridSearchCV per model. Returns (fitted dict, summary table)."""
    cv = cv_splitter()
    rows, fitted = [], {}

    base_scores = -cross_val_score(NeighbourhoodMedian(), X_train, y_train, cv=cv, scoring="neg_mean_absolute_error")
    lo, hi = ci95(base_scores)
    rows.append({"model": "baseline-neighbourhood-median", "cv_mae": base_scores.mean(),
                 "cv_mae_std": base_scores.std(ddof=1), "ci_low": lo, "ci_high": hi, "best_params": "{}"})
    fitted["baseline-neighbourhood-median"] = NeighbourhoodMedian().fit(X_train, y_train)

    for name, (estimator, grid) in model_specs(X_train).items():
        gs = GridSearchCV(estimator, grid, cv=cv, scoring="neg_mean_absolute_error", n_jobs=-1, refit=True)
        gs.fit(X_train, y_train)
        i = gs.best_index_
        fold = -np.array([gs.cv_results_[f"split{k}_test_score"][i] for k in range(CV_FOLDS)])
        lo, hi = ci95(fold)
        best_params = json.dumps({k.replace("model__", ""): v for k, v in gs.best_params_.items()})
        rows.append({"model": name, "cv_mae": fold.mean(), "cv_mae_std": fold.std(ddof=1),
                     "ci_low": lo, "ci_high": hi, "best_params": best_params})
        fitted[name] = gs.best_estimator_
        log(f"{name}: CV MAE {fold.mean():.2f} EUR  best {gs.best_params_}")
    return fitted, pd.DataFrame(rows).sort_values("cv_mae").reset_index(drop=True)


def estimate_range(estimator, X_train, y_train) -> dict:
    """Typical range for the demo, from out-of-fold residuals on the training data.

    lower_residual and upper_residual are the fixed band (quantiles of the residuals); the scale_* and *_z keys
    make the band depend on the predicted price (see src/prediction_range.py)."""
    pred = cross_val_predict(estimator, X_train, y_train, cv=cv_splitter())
    resid = np.asarray(y_train) - pred
    lo, hi = np.quantile(resid, RANGE_QUANTILES)
    return {"lower_residual": float(lo), "upper_residual": float(hi),
            "coverage": RANGE_QUANTILES[1] - RANGE_QUANTILES[0],
            **prediction_range.fit_scale(pred, resid, RANGE_QUANTILES)}


def train_clusters(X_train: pd.DataFrame, k_range=range(2, 9)):
    """Unsupervised: KMeans on scaled listing features; k picked by silhouette score."""
    prep = build_preprocessor(X_train, scale=True)
    Z = prep.fit_transform(X_train)
    scores = {}
    for k in k_range:
        labels = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit_predict(Z)
        scores[k] = silhouette_score(Z, labels)
    best_k = max(scores, key=scores.get)
    model = Pipeline([("prep", prep), ("kmeans", KMeans(n_clusters=best_k, n_init=10, random_state=SEED))])
    model.fit(X_train)
    return model, scores


def save_models(fitted: dict, summary: pd.DataFrame, X_train, y_train, models_dir: Path = MODELS_DIR) -> str:
    """Save trained-model-<n>.pkl for every model and final-model.pkl for the best CV MAE."""
    models_dir.mkdir(exist_ok=True)
    files = {}
    for n, name in enumerate(fitted):
        files[name] = f"trained-model-{n}.pkl"
        joblib.dump(fitted[name], models_dir / files[name])
    summary = summary.assign(file=summary["model"].map(files))
    summary.to_csv(models_dir / "cv-results.csv", index=False)

    best = summary[summary["model"] != "baseline-neighbourhood-median"].iloc[0]["model"]
    joblib.dump(fitted[best], models_dir / "final-model.pkl")
    rng = estimate_range(fitted[best], X_train, y_train)
    rng["model"] = best
    (models_dir / "prediction-range.json").write_text(json.dumps(rng, indent=2), encoding="utf-8")
    return best


def load_market_index(table_path: Path = TABLE_PATH) -> dict | None:
    """The price level of the snapshot, written by data processing next to the table (None if absent)."""
    path = Path(table_path).with_name(MARKET_INDEX_NAME)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def save_app_metadata(
    train: pd.DataFrame, X_train: pd.DataFrame, models_dir: Path = MODELS_DIR, market_index: dict | None = None
) -> dict:
    """What the demo needs without reading data/: neighbourhoods it covers, their location score,
    property types and the exact feature columns the model expects.

    Built from the TRAINING split only, so "covered" means the model saw enough listings there."""
    df = train
    counts = df["neighbourhood"].value_counts().sort_index().sort_values(ascending=False, kind="stable")  # ties by name
    covered = counts[counts >= APP_MIN_LISTINGS].index
    meta = {
        "neighbourhoods": {n: float(df.loc[df["neighbourhood"] == n, "location_score"].iloc[0]) for n in covered},
        "property_types": sorted(df["property_type"].unique().tolist()),
        "feature_columns": X_train.columns.tolist(),
        "listings_per_neighbourhood": {n: int(counts[n]) for n in covered},
        "n_train": len(train),
    }
    if market_index is not None:
        # prices from this model are at the level of this snapshot; for another snapshot multiply them, and the
        # typical range, by index(new snapshot) / market_index_eur (see data_processing.rescale)
        meta["market_index_eur"] = market_index["market_index_eur"]
        meta["market_index_snapshot"] = market_index["snapshot"]
    (models_dir / "app-metadata.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return meta


def record_run(models_dir: Path, table_path: Path, train, test, X_train, summary, best, sil) -> Path:
    """Write what is needed to repeat and audit this training run (see src/runinfo.py)."""
    candidates = summary[["model", "cv_mae", "cv_mae_std"]].round(4).to_dict("records")
    return runinfo.update_run_metadata(
        models_dir,
        trained_utc=runinfo.now_utc(),
        data={
            "snapshot": SNAPSHOT_DATE,
            "table": str(table_path),
            "table_sha256": runinfo.file_sha256(table_path),
            "rows": len(train) + len(test),
            "market_index": load_market_index(table_path),
            "target": TARGET,
            "features": X_train.columns.tolist(),
        },
        split={"strategy": "random", "test_size": TEST_SIZE, "seed": SEED, "n_train": len(train), "n_test": len(test)},
        selection={
            "rule": "lowest cross-validated MAE on the training set; the test set is not used",
            "cv_folds": CV_FOLDS,
            "final_model": best,
            "candidates": candidates,
        },
        kmeans_silhouette={str(k): round(float(v), 4) for k, v in sil.items()},
        code=runinfo.git_revision(),
        environment=runinfo.environment(),
    )


def main(
    table_path: Path = TABLE_PATH,
    train_path: Path = TRAIN_PATH,
    test_path: Path = TEST_PATH,
    models_dir: Path = MODELS_DIR,
):
    df = assert_valid(load_table(table_path))  # the same schema check as at the end of data processing
    train, test = split_data(df)
    for path, part in ((train_path, train), (test_path, test)):
        path.parent.mkdir(parents=True, exist_ok=True)
        part.to_csv(path, index=False)
    print(f"train {train.shape}, test {test.shape}")

    X_train, y_train = split_xy(train)
    fitted, summary = fit_all(X_train, y_train)
    print(summary.round(2).to_string(index=False))

    best = save_models(fitted, summary, X_train, y_train, models_dir)
    save_app_metadata(train, X_train, models_dir, load_market_index(table_path))
    clusters, sil = train_clusters(X_train)
    joblib.dump(clusters, models_dir / "kmeans-clusters.pkl")
    record_run(models_dir, table_path, train, test, X_train, summary, best, sil)
    artifacts.write_checksums(models_dir)  # after the last model file is written
    print(f"\nfinal model (lowest CV MAE): {best}")
    print("KMeans silhouette by k:", {k: round(v, 3) for k, v in sil.items()})


if __name__ == "__main__":
    main()
