"""Checks that the guide's quick start and the Flask example in examples/flask-api keep working."""
import importlib.util
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GUIDE = (ROOT / "docs" / "USING_THE_MODEL.md").read_text(encoding="utf-8")
SPEC_PATH = ROOT / "examples" / "flask-api" / "app.py"


def load_example():
    pytest.importorskip("flask")
    spec = importlib.util.spec_from_file_location("flask_api_example", SPEC_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_guide_quick_start_runs(monkeypatch, capsys):
    code = re.search(r"```python\n(.*?)```", GUIDE, re.S).group(1)
    monkeypatch.chdir(ROOT)
    exec(compile(code, "USING_THE_MODEL.md", "exec"), {})  # our own documentation example
    shown = re.search(r"suggested price: (\d+) EUR, typical range (\d+) to (\d+) EUR", capsys.readouterr().out)
    price, low, high = (int(x) for x in shown.groups())
    assert 20 <= low <= price <= high <= 300


def test_flask_example_predicts_and_matches_the_guide():
    client = load_example().create_app().test_client()
    assert client.get("/health").get_json() == {"status": "ok"}
    reply = client.post("/predict", json={"neighbourhood": "Embajadores"})
    assert reply.status_code == 200
    body = reply.get_json()
    assert body["range_eur"]["low"] <= body["price_eur"] <= body["range_eur"]["high"]
    shown = re.search(r'"price_eur": (\d+), "range_eur": \{"high": (\d+), "low": (\d+)\}', GUIDE)
    got = (body["price_eur"], body["range_eur"]["high"], body["range_eur"]["low"])
    assert got == tuple(int(x) for x in shown.groups())


@pytest.mark.parametrize("body", [
    {}, {"neighbourhood": "Barcelona"}, {"neighbourhood": "Sol", "guests": 3}, {"neighbourhood": "Sol", "guests": True},
    {"neighbourhood": "Sol", "min_nights": 99}, {"neighbourhood": "Sol", "studio": "yes"},
    {"neighbourhood": "Sol", "amenities": {"pool": True}}, {"neighbourhood": "Sol", "property_type": "Castle"},
    [1],
])
def test_flask_example_rejects_invalid_input(body):
    reply = load_example().create_app().test_client().post("/predict", json=body)
    assert reply.status_code == 400 and "error" in reply.get_json()


def test_flask_example_refuses_a_changed_model_file(tmp_path):
    module = load_example()
    for name in ["final-model.pkl", "SHA256SUMS", "prediction-range.json", "app-metadata.json"]:
        shutil.copy(ROOT / "models" / name, tmp_path / name)
    with (tmp_path / "final-model.pkl").open("ab") as handle:
        handle.write(b"x")
    with pytest.raises(RuntimeError, match="checksum"):
        module.create_app(tmp_path)
