"""Minimal Flask API around the Madrid price model: POST /predict returns a price and a typical range.

Run it from this folder:      flask --app app run
Production (Render etc.):     gunicorn "app:create_app()"

The model is a pickle. Pickles can run code when loaded, so the file is only opened after its SHA-256
matches models/SHA256SUMS. Use the same package versions as in requirements.txt.
"""
import hashlib
import json
import os
from pathlib import Path

import joblib
import pandas as pd
from flask import Flask, jsonify, request

DEFAULT_MODELS_DIR = Path(__file__).resolve().parents[2] / "models"
MIN_PRICE_EUR, MAX_PRICE_EUR = 20, 300  # the model was trained on prices between 20 and 300 EUR
AMENITIES = ["has_wifi", "has_kitchen", "has_air_conditioning", "has_heating", "has_washer", "has_elevator",
             "has_tv", "has_workspace", "has_dishwasher", "has_self_check_in"]
DEFAULT_AMENITIES = {"has_wifi", "has_kitchen"}  # on unless the request says otherwise


class BadRequest(ValueError):
    """The request body is not valid; the message is safe to return to the caller."""


def load_verified(models_dir: Path, name: str):
    """Load a model file only if it matches models/SHA256SUMS."""
    sums_file = models_dir / "SHA256SUMS"
    if not sums_file.is_file():
        raise RuntimeError(f"{sums_file} is missing: the model cannot be verified.")
    sums = {}
    for line in sums_file.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, file_name = line.split("  ", 1)
            sums[file_name.strip()] = digest
    if sums.get(name) != hashlib.sha256((models_dir / name).read_bytes()).hexdigest():
        raise RuntimeError(f"{name} does not match its checksum: it was not loaded.")
    return joblib.load(models_dir / name)


def band(price_range: dict, price: float) -> tuple:
    """Typical range around a predicted price. Same formula as src/prediction_range.py, copied so that this file
    runs on its own: the half-width follows the model's past errors at that price (older range files without
    the scale keys fall back to the fixed band)."""
    if "scale_slope" not in price_range:
        return price + price_range["lower_residual"], price + price_range["upper_residual"]
    scale = max(price_range["scale_slope"] * price + price_range["scale_intercept"], price_range["scale_floor"])
    return price + price_range["lower_z"] * scale, price + price_range["upper_z"] * scale


def one_of(body: dict, key: str, allowed, default=None):
    value = body.get(key, default)
    if value is None:
        raise BadRequest(f"'{key}' is required")
    if isinstance(value, bool) or value not in allowed:
        raise BadRequest(f"'{key}' must be one of {list(allowed)}")
    return value


def build_row(body: dict, meta: dict) -> pd.DataFrame:
    """Validate the request and return the one-row table the model expects."""
    if not isinstance(body, dict):
        raise BadRequest("send a JSON object")
    neighbourhood = one_of(body, "neighbourhood", list(meta["neighbourhoods"]))
    studio = body.get("studio", False)
    if not isinstance(studio, bool):
        raise BadRequest("'studio' must be true or false")
    amenities = body.get("amenities", {})
    if not isinstance(amenities, dict) or set(amenities) - set(AMENITIES) or \
            not all(isinstance(v, bool) for v in amenities.values()):
        raise BadRequest(f"'amenities' must map names from {AMENITIES} to true or false")
    flags = {flag: int(amenities.get(flag, flag in DEFAULT_AMENITIES)) for flag in AMENITIES}
    min_nights = body.get("min_nights", 2)
    if isinstance(min_nights, bool) or not isinstance(min_nights, int) or not 1 <= min_nights <= 30:
        raise BadRequest("'min_nights' must be a whole number from 1 to 30")
    row = {
        "neighbourhood": neighbourhood,
        "location_score": meta["neighbourhoods"][neighbourhood],
        "property_type": one_of(body, "property_type", meta["property_types"], "Entire rental unit"),
        "accommodates": one_of(body, "guests", [1, 2], 2),
        "bedrooms": 0 if studio else 1,
        "is_studio": int(studio),
        "beds": one_of(body, "beds", [1, 2], 1),
        "bathrooms": float(one_of(body, "bathrooms", [1, 1.5, 2], 1)),
        "minimum_nights": min_nights,
        **flags,
    }
    return pd.DataFrame([row])[meta["feature_columns"]]


def create_app(models_dir=None) -> Flask:
    models_dir = Path(models_dir or os.environ.get("MODELS_DIR", DEFAULT_MODELS_DIR))
    model = load_verified(models_dir, "final-model.pkl")
    price_range = json.loads((models_dir / "prediction-range.json").read_text(encoding="utf-8"))
    meta = json.loads((models_dir / "app-metadata.json").read_text(encoding="utf-8"))
    if list(getattr(model, "feature_names_in_", meta["feature_columns"])) != meta["feature_columns"]:
        raise RuntimeError("The model and app-metadata.json disagree about the feature columns.")

    app = Flask(__name__)

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/options")
    def options():
        return jsonify(neighbourhoods=list(meta["neighbourhoods"]), property_types=meta["property_types"],
                       guests=[1, 2], beds=[1, 2], bathrooms=[1, 1.5, 2], min_nights=[1, 30], amenities=AMENITIES)

    @app.post("/predict")
    def predict():
        try:
            row = build_row(request.get_json(silent=True), meta)
        except BadRequest as error:
            return jsonify(error=str(error)), 400
        price = min(max(float(model.predict(row)[0]), MIN_PRICE_EUR), MAX_PRICE_EUR)
        raw_low, raw_high = band(price_range, price)
        low = min(price, max(MIN_PRICE_EUR, raw_low))
        high = max(price, min(MAX_PRICE_EUR, raw_high))
        return jsonify(price_eur=round(price), range_eur={"low": round(low), "high": round(high)},
                       note="A reference range for a first-time host, not an exact price. "
                            "Prices are at the September 2026 level.")

    return app
