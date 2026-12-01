"""Checks the FastAPI example, its monitor script and the deployment guide's claims about them."""
import importlib.util
import json
import re
import shutil
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FASTAPI_DIR = ROOT / "examples" / "fastapi-api"
GUIDES = (ROOT / "docs" / "DEPLOYMENT_GUIDES.md").read_text(encoding="utf-8")


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fastapi_client(models_dir=None):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # starlette warns that its test client prefers httpx2
        from fastapi.testclient import TestClient
        return TestClient(load(FASTAPI_DIR / "app.py", "fastapi_example").create_app(models_dir))


def test_predicts_and_matches_the_guide():
    reply = fastapi_client().post("/predict", json={"neighbourhood": "Embajadores"})
    assert reply.status_code == 200
    body = reply.json()
    assert body["range_eur"]["low"] <= body["price_eur"] <= body["range_eur"]["high"]
    shown = re.search(r'"price_eur": (\d+), "range_eur": \{"low": (\d+), "high": (\d+)\}', GUIDES)
    assert (body["price_eur"], body["range_eur"]["low"], body["range_eur"]["high"]) == tuple(map(int, shown.groups()))


def test_gives_the_same_price_as_the_flask_example():
    pytest.importorskip("flask")
    flask_client = load(ROOT / "examples" / "flask-api" / "app.py", "flask_example").create_app().test_client()
    fast = fastapi_client()
    for body in [{"neighbourhood": "Sol"}, {"neighbourhood": "Palacio", "studio": True, "min_nights": 7},
                 {"neighbourhood": "Cortes", "bathrooms": 1.5, "amenities": {"has_washer": True, "has_wifi": False}}]:
        from_fastapi = fast.post("/predict", json=body).json()["price_eur"]
        from_flask = flask_client.post("/predict", json=body).get_json()["price_eur"]
        assert from_fastapi == from_flask


@pytest.mark.parametrize("body", [
    {}, {"neighbourhood": "Barcelona"}, {"neighbourhood": "Sol", "guests": 3}, {"neighbourhood": "Sol", "guests": True},
    {"neighbourhood": "Sol", "beds": True}, {"neighbourhood": "Sol", "guests": "2"},
    {"neighbourhood": "Sol", "min_nights": 99},
    {"neighbourhood": "Sol", "studio": "yes"}, {"neighbourhood": "Sol", "amenities": {"pool": True}},
    {"neighbourhood": "Sol", "unknown_field": 1}, {"neighbourhood": "Sol", "property_type": "Castle"}, [1],
])
def test_rejects_invalid_input(body):
    reply = fastapi_client().post("/predict", json=body)
    assert reply.status_code == 422 and reply.json()["error"]


def test_refuses_a_changed_model_file(tmp_path):
    for name in ["final-model.pkl", "SHA256SUMS", "prediction-range.json", "app-metadata.json"]:
        shutil.copy(ROOT / "models" / name, tmp_path / name)
    with (tmp_path / "final-model.pkl").open("ab") as handle:
        handle.write(b"x")
    with pytest.raises(RuntimeError, match="checksum"):
        fastapi_client(tmp_path)


def test_the_four_model_files_in_the_dockerfile_are_enough():
    """The image copies only these files: the app must start with nothing else from models/."""
    dockerfile = (FASTAPI_DIR / "Dockerfile").read_text(encoding="utf-8")
    copied = re.search(r"COPY (models/final-model.pkl.*?) models/\n", dockerfile).group(1).split()
    names = ["SHA256SUMS", "app-metadata.json", "final-model.pkl", "prediction-range.json"]
    assert sorted(Path(p).name for p in copied) == names


def test_every_prediction_and_rejection_is_logged_as_json():
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    client = fastapi_client()
    import logging
    lines = []

    class Collect(logging.Handler):
        def emit(self, record):
            lines.append(record.getMessage())

    logger = logging.getLogger("price-api")
    collector = Collect()
    logger.addHandler(collector)
    try:
        client.post("/predict", json={"neighbourhood": "Sol", "studio": True})
        client.post("/predict", json={"neighbourhood": "Paris"})
    finally:
        logger.removeHandler(collector)
    events = [json.loads(line) for line in lines]
    assert [e["event"] for e in events] == ["prediction", "rejected"]
    assert {"neighbourhood", "price_eur", "latency_ms", "model_sha256", "studio"} <= set(events[0])


def monitor():
    return load(FASTAPI_DIR / "monitor.py", "monitor_example")


def log_lines():
    pred = {"event": "prediction", "ts": 1.0, "studio": False, "min_nights": 2, "model_sha256": "abc"}
    return [
        json.dumps({**pred, "neighbourhood": "Sol", "price_eur": 150, "latency_ms": 10.0}),
        json.dumps({**pred, "neighbourhood": "Sol", "price_eur": 170, "latency_ms": 30.0, "studio": True}),
        json.dumps({"event": "rejected", "ts": 2.0, "path": "/predict", "problems": ["x"]}),
        "INFO:     127.0.0.1 - POST /predict 200",  # a non-JSON line is ignored
        json.dumps({"event": "something-else"}),
    ]


def test_monitor_summarises_the_log():
    summary = monitor().summarise(monitor().read_events(log_lines()))
    assert summary["predictions"] == 2 and summary["rejected"] == 1 and summary["rejected_share"] == 0.333
    assert summary["price_eur"] == {"mean": 160, "min": 150, "max": 170}
    assert summary["by_neighbourhood"] == {"Sol": 2} and summary["studio_share"] == 0.5
    assert summary["model_versions"] == ["abc"]


def test_monitor_exit_code_follows_the_alert_limits(tmp_path, capsys):
    log = tmp_path / "api.log"
    log.write_text("\n".join(log_lines()), encoding="utf-8")
    assert monitor().main([str(log)]) == 0
    assert monitor().main([str(log), "--alert-rejected", "0.5"]) == 0
    assert monitor().main([str(log), "--alert-rejected", "0.2"]) == 1
    assert monitor().main([str(log), "--alert-p95-ms", "5"]) == 1
    assert "ALERT" in capsys.readouterr().err


def test_monitor_handles_an_empty_log(tmp_path):
    log = tmp_path / "empty.log"
    log.write_text("", encoding="utf-8")
    assert monitor().main([str(log), "--alert-rejected", "0.1", "--alert-p95-ms", "1"]) == 0
