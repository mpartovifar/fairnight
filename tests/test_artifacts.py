import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from src import artifacts

MODELS = Path(__file__).resolve().parent.parent / "models"


def make_folder(tmp_path):
    (tmp_path / "a.pkl").write_bytes(b"first model")
    (tmp_path / "b.pkl").write_bytes(b"second model")
    (tmp_path / "notes.json").write_text("{}")  # not a pickle: not part of the list
    return tmp_path


def test_sha256_matches_hashlib(tmp_path):
    (tmp_path / "f").write_bytes(b"abc")
    assert artifacts.sha256_of(tmp_path / "f") == hashlib.sha256(b"abc").hexdigest()


def test_checksums_list_every_pickle_sorted_and_nothing_else(tmp_path):
    folder = make_folder(tmp_path)
    path = artifacts.write_checksums(folder)
    lines = path.read_text().splitlines()
    assert [line.split("  ")[1] for line in lines] == ["a.pkl", "b.pkl"]
    assert artifacts.verify(folder) == ["a.pkl", "b.pkl"]


def test_a_changed_file_is_detected(tmp_path):
    folder = make_folder(tmp_path)
    artifacts.write_checksums(folder)
    (folder / "a.pkl").write_bytes(b"tampered")
    with pytest.raises(artifacts.ArtifactIntegrityError, match=r"a\.pkl does not match"):
        artifacts.verify(folder, ["a.pkl"])
    assert artifacts.verify(folder, ["b.pkl"]) == ["b.pkl"]  # the other file is still fine


def test_a_file_missing_from_the_list_or_from_disk_is_detected(tmp_path):
    folder = make_folder(tmp_path)
    artifacts.write_checksums(folder)
    (folder / "c.pkl").write_bytes(b"added later")
    with pytest.raises(artifacts.ArtifactIntegrityError, match=r"c\.pkl is not in SHA256SUMS"):
        artifacts.verify(folder, ["c.pkl"])
    (folder / "b.pkl").unlink()
    with pytest.raises(artifacts.ArtifactIntegrityError, match=r"b\.pkl is listed .* but missing"):
        artifacts.verify(folder, ["b.pkl"])


def test_without_a_checksum_file_nothing_can_be_verified(tmp_path):
    with pytest.raises(artifacts.ArtifactIntegrityError, match="cannot verify"):
        artifacts.verify(make_folder(tmp_path))


def test_the_committed_model_files_match_their_checksums():
    """Fails when a model file in models/ is changed (or added) without refreshing models/SHA256SUMS."""
    checked = artifacts.verify(MODELS)
    assert set(checked) == {p.name for p in MODELS.glob("*.pkl")}


# --- release gate: the committed model and its results are checked before anything is served ------------------
def test_the_final_model_beats_the_baseline_on_the_test_set():
    results = pd.read_csv(MODELS / "test-results.csv").set_index("model")
    final = json.loads((MODELS / "prediction-range.json").read_text(encoding="utf-8"))["model"]
    assert results.loc[final, "mae_eur"] < results.loc["baseline-neighbourhood-median", "mae_eur"]
    assert np.isfinite(results.to_numpy()).all()


def test_the_final_model_is_the_one_with_the_lowest_cross_validated_error():
    cv = pd.read_csv(MODELS / "cv-results.csv")
    best = cv[cv["model"] != "baseline-neighbourhood-median"].sort_values("cv_mae").iloc[0]["model"]
    final = json.loads((MODELS / "prediction-range.json").read_text(encoding="utf-8"))
    assert final["model"] == best  # chosen by cross-validation, not by the test set
    assert final["lower_residual"] < 0 < final["upper_residual"] and final["coverage"] == pytest.approx(0.8)


def test_range_coverage_on_the_test_set_is_close_to_the_target():
    groups = pd.read_csv(MODELS / "test-by-group.csv")
    overall = groups[groups["group_type"] == "all"].iloc[0]
    assert 0.70 <= overall["range_coverage"] <= 0.95  # the range is meant to cover about 80%
    assert (groups["n"] > 0).all()


def test_the_final_model_loads_and_gives_a_plausible_price_for_a_typical_apartment():
    model = artifacts.verify(MODELS, ["final-model.pkl"]) and joblib.load(MODELS / "final-model.pkl")
    meta = json.loads((MODELS / "app-metadata.json").read_text(encoding="utf-8"))
    assert list(model.feature_names_in_) == meta["feature_columns"]  # the model and the app agree on the columns
    area = next(iter(meta["neighbourhoods"]))
    row = {"neighbourhood": area, "location_score": meta["neighbourhoods"][area], "property_type": "Entire rental unit",
           "accommodates": 2, "bedrooms": 1, "is_studio": 0, "beds": 1, "bathrooms": 1.0, "minimum_nights": 2}
    row.update({c: 0 for c in meta["feature_columns"] if c.startswith("has_")})
    price = float(model.predict(pd.DataFrame([row])[meta["feature_columns"]])[0])
    assert np.isfinite(price) and 20 <= price <= 300


def test_the_committed_metadata_records_the_price_level_the_model_was_trained_at():
    meta = json.loads((MODELS / "app-metadata.json").read_text(encoding="utf-8"))
    summary = json.loads((MODELS / "temporal-validation-summary.json").read_text(encoding="utf-8"))
    assert 60 <= meta["market_index_eur"] <= 400  # a plausible nightly price
    # the temporal check rescales from the same level that the model was trained at
    assert summary["market_index_eur"][summary["current_snapshot"]] == meta["market_index_eur"]
    assert meta["market_index_snapshot"] == summary["current_snapshot"]

