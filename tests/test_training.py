import json

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import Pipeline

from src import training as tr
from src.baseline import NeighbourhoodMedian


def test_split_is_reproducible_and_disjoint(table):
    a_train, a_test = tr.split_data(table)
    b_train, b_test = tr.split_data(table)
    assert a_train["id"].tolist() == b_train["id"].tolist() and a_test["id"].tolist() == b_test["id"].tolist()
    assert len(a_test) == round(len(table) * tr.TEST_SIZE)
    assert set(a_train["id"]).isdisjoint(a_test["id"]) and len(a_train) + len(a_test) == len(table)


def test_features_exclude_target_ids_and_dropped_columns(table):
    X, y = tr.split_xy(table)
    assert y.name == tr.TARGET and tr.TARGET not in X.columns
    assert not set(tr.DROP) & set(X.columns)
    assert {"neighbourhood", "location_score", "has_dishwasher", "minimum_nights"} <= set(X.columns)


@pytest.mark.parametrize("scale", [True, False])
def test_preprocessor_imputes_and_encodes(table, scale):
    X, _ = tr.split_xy(table)
    assert X.isna().any().any()  # the fixture has missing values
    Z = tr.build_preprocessor(X, scale=scale).fit_transform(X)
    Z = Z.toarray() if hasattr(Z, "toarray") else Z
    assert not np.isnan(Z).any() and Z.shape[0] == len(X)


def test_preprocessor_handles_an_unseen_category(table):
    X, _ = tr.split_xy(table)
    prep = tr.build_preprocessor(X, scale=False).fit(X)
    new = X.head(2).copy()
    new["neighbourhood"] = "Never seen before"
    assert prep.transform(new).shape[0] == 2  # handle_unknown="ignore"


def test_model_specs_are_six_pipelines_with_grids(table):
    X, _ = tr.split_xy(table)
    specs = tr.model_specs(X)
    assert list(specs) == ["ridge", "knn", "random-forest", "gradient-boosting", "xgboost", "lightgbm"]
    for estimator, grid in specs.values():
        assert isinstance(estimator, Pipeline) and list(estimator.named_steps) == ["prep", "model"]
        assert grid and all(k.startswith("model__") for k in grid)


def test_ci95_brackets_the_mean():
    lo, hi = tr.ci95(np.array([30.0, 32.0, 34.0, 36.0, 38.0]))
    assert lo < 34.0 < hi and lo == pytest.approx(34 - 2.776 * np.sqrt(10 / 5), abs=0.01)


def test_a_grid_search_fits_and_beats_nothing_silly(table):
    train, test = tr.split_data(table)
    X, y = tr.split_xy(train)
    estimator, _ = tr.model_specs(X)["ridge"]
    gs = GridSearchCV(estimator, {"model__alpha": [0.1, 1.0]}, cv=tr.cv_splitter(),
                      scoring="neg_mean_absolute_error").fit(X, y)
    Xt, yt = tr.split_xy(test)
    mae = np.abs(gs.predict(Xt) - yt).mean()
    baseline_mae = np.abs(NeighbourhoodMedian().fit(X, y).predict(Xt) - yt).mean()
    assert mae < baseline_mae  # the synthetic price depends on amenities, which a neighbourhood median ignores


def test_estimate_range_is_ordered(table):
    X, y = tr.split_xy(table)
    estimator, _ = tr.model_specs(X)["ridge"]
    out = tr.estimate_range(estimator, X, y)
    assert out["lower_residual"] < 0 < out["upper_residual"] and out["coverage"] == pytest.approx(0.8)
    assert out["lower_z"] < 0 < out["upper_z"] and out["scale_floor"] > 0  # the conditional band is there too


def test_train_clusters_returns_a_model_and_scores(table):
    X, _ = tr.split_xy(table)
    model, scores = tr.train_clusters(X, k_range=range(2, 5))
    assert set(scores) == {2, 3, 4} and all(-1 <= v <= 1 for v in scores.values())
    assert model.named_steps["kmeans"].n_clusters == max(scores, key=scores.get)
    assert set(model.predict(X)) <= set(range(model.named_steps["kmeans"].n_clusters))


def test_save_models_writes_everything_the_app_and_evaluation_need(table, tmp_path):
    train, _ = tr.split_data(table)
    X, y = tr.split_xy(train)
    ridge = tr.model_specs(X)["ridge"][0].fit(X, y)
    fitted = {"baseline-neighbourhood-median": NeighbourhoodMedian().fit(X, y), "ridge": ridge}
    summary = pd.DataFrame({"model": ["ridge", "baseline-neighbourhood-median"], "cv_mae": [10.0, 20.0]})
    best = tr.save_models(fitted, summary, X, y, models_dir=tmp_path)
    assert best == "ridge"
    files = {p.name for p in tmp_path.iterdir()}
    assert {"trained-model-0.pkl", "trained-model-1.pkl", "final-model.pkl", "cv-results.csv",
            "prediction-range.json"} <= files
    assert joblib.load(tmp_path / "final-model.pkl").predict(X.head(3)).shape == (3,)
    assert json.loads((tmp_path / "prediction-range.json").read_text())["model"] == "ridge"
    index = pd.read_csv(tmp_path / "cv-results.csv").set_index("model")["file"]
    assert index["baseline-neighbourhood-median"] == "trained-model-0.pkl"


def test_save_app_metadata_uses_the_training_split_and_sorts_ties_by_name(table, tmp_path):
    X, _ = tr.split_xy(table)
    meta = tr.save_app_metadata(table, X, models_dir=tmp_path)
    counts = meta["listings_per_neighbourhood"]
    assert list(meta["neighbourhoods"]) == sorted(meta["neighbourhoods"], key=lambda n: (-counts[n], n))
    assert meta["n_train"] == len(table) and meta["feature_columns"] == X.columns.tolist()
    assert all(v >= tr.APP_MIN_LISTINGS for v in meta["listings_per_neighbourhood"].values())
    assert meta["neighbourhoods"]["Alpha"] == pytest.approx(4.70)
    assert json.loads((tmp_path / "app-metadata.json").read_text()) == meta


def test_save_app_metadata_records_the_price_level_of_the_snapshot(table, tmp_path):
    X, _ = tr.split_xy(table)
    index = {"snapshot": "2026-09-17", "market_index_eur": 150.64, "listings": 2693}
    meta = tr.save_app_metadata(table, X, models_dir=tmp_path, market_index=index)
    assert meta["market_index_eur"] == 150.64 and meta["market_index_snapshot"] == "2026-09-17"
    assert "market_index_eur" not in tr.save_app_metadata(table, X, models_dir=tmp_path)  # optional


def test_load_market_index_reads_the_file_next_to_the_table(tmp_path):
    table_path = tmp_path / "listings-clean.csv"
    assert tr.load_market_index(table_path) is None
    (tmp_path / "market-index.json").write_text(json.dumps({"market_index_eur": 123.4}), encoding="utf-8")
    assert tr.load_market_index(table_path)["market_index_eur"] == 123.4
