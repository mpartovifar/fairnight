"""FastAPI service around the Madrid price model, with request logging for monitoring.

Run from this folder:   uvicorn app:create_app --factory --reload
In a container:         see Dockerfile (build from the repository root)
API docs (generated):   http://127.0.0.1:8000/docs

The model is a pickle. Pickles can run code when loaded, so the file is only opened after its SHA-256
matches models/SHA256SUMS. Use the same package versions as in requirements.txt.

Every prediction and every rejected request is written to stdout as one JSON line (see log_event), which
monitor.py can summarise. Inputs are logged, so do not add personal data to this API without a plan for it.
"""
import hashlib
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

DEFAULT_MODELS_DIR = Path(__file__).resolve().parents[2] / "models"
MIN_PRICE_EUR, MAX_PRICE_EUR = 20, 300  # the model was trained on prices between 20 and 300 EUR
NOTE = "A reference range for a first-time host, not an exact price. Prices are at the September 2026 level."


class Amenities(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    has_wifi: bool = True
    has_kitchen: bool = True
    has_air_conditioning: bool = False
    has_heating: bool = False
    has_washer: bool = False
    has_elevator: bool = False
    has_tv: bool = False
    has_workspace: bool = False
    has_dishwasher: bool = False
    has_self_check_in: bool = False


class Listing(BaseModel):
    """One apartment. Strict: "2" is rejected where 2 is expected, and unknown fields are refused."""
    model_config = ConfigDict(strict=True, extra="forbid")
    neighbourhood: str
    studio: bool = False
    guests: Literal[1, 2] = 2
    beds: Literal[1, 2] = 1
    bathrooms: Literal[1, 1.5, 2] = 1
    min_nights: int = Field(2, ge=1, le=30)
    property_type: str = "Entire rental unit"
    amenities: Amenities = Field(default_factory=Amenities)

    @field_validator("guests", "beds", "bathrooms", mode="before")
    @classmethod
    def not_a_bool(cls, value):
        """In Python True == 1, so a Literal of numbers would accept true. Refuse it."""
        if isinstance(value, bool):
            raise ValueError("must be a number, not true or false")
        return value


class Prediction(BaseModel):
    price_eur: int
    range_eur: dict[str, int]
    note: str


logger = logging.getLogger("price-api")


def setup_logging() -> None:
    """One JSON object per line on stdout, which is what container platforms collect."""
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False


def log_event(event: str, **fields) -> None:
    logger.info(json.dumps({"event": event, "ts": round(time.time(), 3), **fields}, default=str))


def load_verified(models_dir: Path, name: str):
    """Load a model file only if it matches models/SHA256SUMS. Returns the model and the file's hash."""
    sums_file = models_dir / "SHA256SUMS"
    if not sums_file.is_file():
        raise RuntimeError(f"{sums_file} is missing: the model cannot be verified.")
    sums = {}
    for line in sums_file.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, file_name = line.split("  ", 1)
            sums[file_name.strip()] = digest
    actual = hashlib.sha256((models_dir / name).read_bytes()).hexdigest()
    if sums.get(name) != actual:
        raise RuntimeError(f"{name} does not match its checksum: it was not loaded.")
    return joblib.load(models_dir / name), actual


def to_row(listing: Listing, meta: dict) -> pd.DataFrame:
    """Check the values the schema cannot know (they come from the model files) and build the model input."""
    if listing.neighbourhood not in meta["neighbourhoods"]:
        raise HTTPException(422, f"'neighbourhood' must be one of {list(meta['neighbourhoods'])}")
    if listing.property_type not in meta["property_types"]:
        raise HTTPException(422, f"'property_type' must be one of {meta['property_types']}")
    row = {
        "neighbourhood": listing.neighbourhood,
        "location_score": meta["neighbourhoods"][listing.neighbourhood],
        "property_type": listing.property_type,
        "accommodates": listing.guests,
        "bedrooms": 0 if listing.studio else 1,
        "is_studio": int(listing.studio),
        "beds": listing.beds,
        "bathrooms": float(listing.bathrooms),
        "minimum_nights": listing.min_nights,
        **{flag: int(on) for flag, on in listing.amenities.model_dump().items()},
    }
    return pd.DataFrame([row])[meta["feature_columns"]]


def create_app(models_dir=None) -> FastAPI:
    setup_logging()
    models_dir = Path(models_dir or os.environ.get("MODELS_DIR", DEFAULT_MODELS_DIR))
    model, model_sha = load_verified(models_dir, "final-model.pkl")
    price_range = json.loads((models_dir / "prediction-range.json").read_text(encoding="utf-8"))
    meta = json.loads((models_dir / "app-metadata.json").read_text(encoding="utf-8"))
    if list(getattr(model, "feature_names_in_", meta["feature_columns"])) != meta["feature_columns"]:
        raise RuntimeError("The model and app-metadata.json disagree about the feature columns.")

    app = FastAPI(title="Madrid nightly price", version="1.0")

    @app.exception_handler(RequestValidationError)
    async def rejected(request: Request, error: RequestValidationError):
        problems = [f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}" for e in error.errors()]
        log_event("rejected", path=request.url.path, problems=problems)
        return JSONResponse(status_code=422, content={"error": problems})

    @app.exception_handler(HTTPException)
    async def refused(request: Request, error: HTTPException):
        log_event("rejected", path=request.url.path, problems=[error.detail])
        return JSONResponse(status_code=error.status_code, content={"error": [error.detail]})

    @app.get("/health")
    def health():
        return {"status": "ok", "model_sha256": model_sha[:12]}

    @app.get("/options")
    def options():
        return {"neighbourhoods": list(meta["neighbourhoods"]), "property_types": meta["property_types"],
                "guests": [1, 2], "beds": [1, 2], "bathrooms": [1, 1.5, 2], "min_nights": [1, 30],
                "amenities": list(Amenities.model_fields)}

    @app.post("/predict", response_model=Prediction)
    def predict(listing: Listing):
        started = time.perf_counter()
        row = to_row(listing, meta)
        price = min(max(float(model.predict(row)[0]), MIN_PRICE_EUR), MAX_PRICE_EUR)
        low = min(price, max(MIN_PRICE_EUR, price + price_range["lower_residual"]))
        high = max(price, min(MAX_PRICE_EUR, price + price_range["upper_residual"]))
        log_event("prediction", neighbourhood=listing.neighbourhood, studio=listing.studio,
                  min_nights=listing.min_nights, price_eur=round(price), model_sha256=model_sha[:12],
                  latency_ms=round((time.perf_counter() - started) * 1000, 1))
        return Prediction(price_eur=round(price), range_eur={"low": round(low), "high": round(high)}, note=NOTE)

    return app
