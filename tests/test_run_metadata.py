import hashlib
import json
from importlib import metadata

from src import runinfo


def test_file_sha256_matches_hashlib_and_handles_a_missing_file(tmp_path):
    path = tmp_path / "data.csv"
    path.write_bytes(b"abc")
    assert runinfo.file_sha256(path) == hashlib.sha256(b"abc").hexdigest()
    assert runinfo.file_sha256(tmp_path / "nope.csv") is None


def test_package_versions_report_installed_and_missing_packages():
    versions = runinfo.package_versions(["numpy", "this-package-does-not-exist"])
    assert versions["numpy"] == metadata.version("numpy")
    assert versions["this-package-does-not-exist"] is None


def test_git_revision_returns_both_keys_even_outside_a_repository(tmp_path):
    outside = runinfo.git_revision(cwd=tmp_path)
    assert set(outside) == {"commit", "uncommitted_changes"}
    here = runinfo.git_revision()
    assert set(here) == {"commit", "uncommitted_changes"}


def test_update_run_metadata_adds_sections_and_keeps_the_others(tmp_path):
    runinfo.update_run_metadata(tmp_path, split={"seed": 42})
    path = runinfo.update_run_metadata(tmp_path, test={"mae": 33.2})
    data = json.loads(path.read_text())
    assert data == {"split": {"seed": 42}, "test": {"mae": 33.2}}
    runinfo.update_run_metadata(tmp_path, split={"seed": 7})  # a section is replaced as a whole
    assert runinfo.read_run_metadata(tmp_path)["split"] == {"seed": 7}
    assert runinfo.read_run_metadata(tmp_path / "empty") == {}
