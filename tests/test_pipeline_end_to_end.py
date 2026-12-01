"""End-to-end smoke test: raw snapshot -> processed table -> training -> evaluation, on synthetic data.

The real data is not in the repo, so this is what CI runs to show that the whole pipeline still works and
that a run can be repeated. It uses the same six model families and pipelines as the real run, with one
setting each instead of the full grid (see the fast_models fixture).
"""
import json
from importlib import metadata

import joblib
import numpy as np
import pandas as pd
import pytest

from src import artifacts
from src import data_processing as dp
from src import evaluation as ev
from src import runinfo
from src import training as tr

EXPECTED_FILES = [
    "final-model.pkl", "kmeans-clusters.pkl", "cv-results.csv", "prediction-range.json",
    "app-metadata.json", "run-metadata.json", "test-results.csv", "test-by-group.csv", artifacts.CHECKSUMS,
] + [f"trained-model-{n}.pkl" for n in range(7)]  # six models and the baseline


def run_pipeline(snapshot, name="run"):
    """Run the three stages the way the README does, but into a temporary folder."""
    root = snapshot["root"] / name
    table = dp.main(raw_path=snapshot["raw"], out_path=snapshot["processed"], metro_path=snapshot["metro"])
    paths = {"train": root / "train.csv", "test": root / "test.csv", "models": root / "models"}
    tr.main(table_path=snapshot["processed"], train_path=paths["train"], test_path=paths["test"],
            models_dir=paths["models"])
    ev.main(test_path=paths["test"], models_dir=paths["models"])
    return table, paths


def test_the_whole_pipeline_runs_and_writes_every_output(raw_snapshot, fast_models):
    table, paths = run_pipeline(raw_snapshot)
    models = paths["models"]

    assert len(table) >= 500  # the 30 private rooms were dropped, the rest kept
    assert paths["train"].exists() and paths["test"].exists()
    for name in EXPECTED_FILES:
        assert (models / name).exists(), name

    # every saved model matches the checksum list written at the end of training
    assert len(artifacts.verify(models)) == 9  # six models, the baseline, the final model and the clusters

    # a working model beats the naive baseline on data whose price rule is known
    results = pd.read_csv(models / "test-results.csv").set_index("model")
    final = json.loads((models / "prediction-range.json").read_text())["model"]
    assert results.loc[final, "mae_eur"] < results.loc["baseline-neighbourhood-median", "mae_eur"]
    assert (results["mae_eur"] > 0).all() and np.isfinite(results.to_numpy()).all()

    # the saved final model predicts plausible prices for the test listings
    test = pd.read_csv(paths["test"])
    X_test, _ = tr.split_xy(test)
    pred = joblib.load(models / "final-model.pkl").predict(X_test)
    assert np.isfinite(pred).all() and pred.min() > 0 and pred.max() < 400

    # the demo's metadata names the columns the model expects
    meta = json.loads((models / "app-metadata.json").read_text())
    assert meta["feature_columns"] == X_test.columns.tolist() and meta["neighbourhoods"]

    # the typical range is meant to cover about 80% of listings; allow for a small test set
    groups = pd.read_csv(models / "test-by-group.csv")
    overall = groups[groups["group_type"] == "all"].iloc[0]
    assert 0.65 <= overall["range_coverage"] <= 0.95
    assert overall["coverage_ci_low"] < overall["range_coverage"] < overall["coverage_ci_high"]


def test_the_run_record_identifies_the_data_code_and_environment(raw_snapshot, fast_models):
    _, paths = run_pipeline(raw_snapshot)
    record = json.loads((paths["models"] / runinfo.FILENAME).read_text())

    assert record["data"]["snapshot"] == dp.SNAPSHOT_DATE
    assert record["data"]["table_sha256"] == runinfo.file_sha256(raw_snapshot["processed"])
    assert record["data"]["features"] == tr.split_xy(pd.read_csv(paths["test"]))[0].columns.tolist()
    assert record["split"]["seed"] == tr.SEED and record["split"]["test_size"] == tr.TEST_SIZE
    assert record["split"]["n_train"] + record["split"]["n_test"] == record["data"]["rows"]
    chosen = json.loads((paths["models"] / "prediction-range.json").read_text())["model"]
    assert record["selection"]["final_model"] == chosen
    assert len(record["selection"]["candidates"]) == 7  # six models and the baseline
    assert set(record["code"]) == {"commit", "uncommitted_changes"}
    assert record["environment"]["packages"]["numpy"] == metadata.version("numpy")
    assert record["test"]["n_test"] == record["split"]["n_test"]
    assert record["test"]["test_file_sha256"] == runinfo.file_sha256(paths["test"])
    assert record["test"]["final_mae_eur"] < record["test"]["baseline_mae_eur"]


def test_a_second_run_gives_the_same_split_models_and_range(raw_snapshot, fast_models):
    _, first = run_pipeline(raw_snapshot, "first")
    _, second = run_pipeline(raw_snapshot, "second")

    assert first["train"].read_bytes() == second["train"].read_bytes()  # same split
    assert first["test"].read_bytes() == second["test"].read_bytes()
    pd.testing.assert_frame_equal(pd.read_csv(first["models"] / "cv-results.csv"),
                                  pd.read_csv(second["models"] / "cv-results.csv"))
    ranges = [(run["models"] / "prediction-range.json").read_text() for run in (first, second)]
    assert ranges[0] == ranges[1]
    X_test, _ = tr.split_xy(pd.read_csv(first["test"]))
    np.testing.assert_allclose(joblib.load(first["models"] / "final-model.pkl").predict(X_test),
                               joblib.load(second["models"] / "final-model.pkl").predict(X_test))


def test_the_pipeline_fails_loudly_without_the_raw_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        dp.main(raw_path=tmp_path / "missing.csv.gz", out_path=tmp_path / "out.csv", metro_path=tmp_path / "m.json")
