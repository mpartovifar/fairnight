"""FastAPI service around the Madrid price model, with request logging for monitoring.

Run from this folder:   uvicorn app:create_app --factory --reload
In a container:         see Dockerfile (build from the repository root)
API docs (generated):   http://127.0.0.1:8000/docs (turn off with API_DOCS=0, as the Dockerfile does)

Settings (environment variables):
  MODELS_DIR      folder with the four model files (default: models/ at the repository root)
  API_KEY         if set, /options and /predict require the header "X-API-Key: <value>"
  API_DOCS        "0" turns off /docs, /redoc and /openapi.json (default: on)
  MAX_BODY_BYTES  largest request body accepted (default: 16384)

The model is a pickle. Pickles can run code when loaded, so the file is read once, hashed, and only those
same bytes are unpickled if the hash matches models/SHA256SUMS. Use the versions in requirements.txt.

Every prediction and every rejected request is written to stdout as one JSON line (see log_event), which
monitor.py can summarise. Oversized bodies (HTTP 413) are refused before the app runs and are not logged.
Inputs are logged, so do not add personal data to this API without a plan for it.
"""
import hashlib
import hmac
import io
import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

MIN_PRICE_EUR, MAX_PRICE_EUR = 20, 300  # the model was trained on prices between 20 and 300 EUR
NOTE = "A reference range for a first-time host, not an exact price. Prices are at the September 2026 level."
MODEL_FILE = "final-model.pkl"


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
    neighbourhood: str = Field(max_length=40)
    studio: bool = False
    guests: Literal[1, 2] = 2
    beds: Literal[1, 2] = 1
    bathrooms: Literal[1, 1.5, 2] = 1
    min_nights: int = Field(2, ge=1, le=30)
    property_type: str = Field("Entire rental unit", max_length=40)
    amenities: Amenities = Field(default_factory=Amenities)

    @field_validator("guests", "beds", "bathrooms", mode="before")
    @classmethod
    def not_a_bool(cls, value):
        """In Python True == 1, so a Literal of numbers would accept true. Refuse it."""
        if isinstance(value, bool):
            raise ValueError("must be a number, not true or false")
        return value


class PriceRange(BaseModel):
    low: int
    high: int


class Prediction(BaseModel):
    price_eur: int
    range_eur: PriceRange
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


def default_models_dir() -> Path:
    """MODELS_DIR, or models/ at the repository root when the app runs from examples/fastapi-api."""
    if os.environ.get("MODELS_DIR"):
        return Path(os.environ["MODELS_DIR"])
    return Path(__file__).resolve().parent.parent.parent / "models"


def load_verified(models_dir: Path, name: str):
    """Unpickle a model file only if its bytes match models/SHA256SUMS. Returns the model and its hash.

    The file is read once: the bytes that are hashed are the bytes that are loaded, so the file cannot be
    swapped between the check and the load."""
    sums_file = models_dir / "SHA256SUMS"
    if not sums_file.is_file():
        raise RuntimeError(f"{sums_file} is missing: the model cannot be verified.")
    sums = {}
    for line in sums_file.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, file_name = line.split("  ", 1)
            sums[file_name.strip()] = digest
    data = (models_dir / name).read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if not hmac.compare_digest(sums.get(name, ""), actual):
        raise RuntimeError(f"{name} does not match its checksum: it was not loaded.")
    return joblib.load(io.BytesIO(data)), actual


def band(price_range: dict, price: float) -> tuple:
    """Typical range around a predicted price. Same formula as src/prediction_range.py, copied so that this file
    runs on its own: the half-width follows the model's past errors at that price (older range files without
    the scale keys fall back to the fixed band)."""
    if "scale_slope" not in price_range:
        return price + price_range["lower_residual"], price + price_range["upper_residual"]
    scale = max(price_range["scale_slope"] * price + price_range["scale_intercept"], price_range["scale_floor"])
    return price + price_range["lower_z"] * scale, price + price_range["upper_z"] * scale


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
    models_dir = Path(models_dir) if models_dir else default_models_dir()
    model, model_sha = load_verified(models_dir, MODEL_FILE)
    price_range = json.loads((models_dir / "prediction-range.json").read_text(encoding="utf-8"))
    meta = json.loads((models_dir / "app-metadata.json").read_text(encoding="utf-8"))
    if list(getattr(model, "feature_names_in_", meta["feature_columns"])) != meta["feature_columns"]:
        raise RuntimeError("The model and app-metadata.json disagree about the feature columns.")

    api_key = os.environ.get("API_KEY", "")
    docs = os.environ.get("API_DOCS", "1") != "0"
    max_body = int(os.environ.get("MAX_BODY_BYTES", "16384"))

    def require_key(request: Request) -> None:
        """No-op unless API_KEY is set. compare_digest avoids leaking the key through response timing."""
        if api_key and not hmac.compare_digest(request.headers.get("x-api-key", "").encode(), api_key.encode()):
            raise HTTPException(401, "missing or wrong X-API-Key header")

    app = FastAPI(title="Madrid nightly price", version="1.0", max_body_size=max_body,
                  docs_url="/docs" if docs else None, redoc_url="/redoc" if docs else None,
                  openapi_url="/openapi.json" if docs else None)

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

    @app.get("/options", dependencies=[Depends(require_key)])
    def options():
        return {"neighbourhoods": list(meta["neighbourhoods"]), "property_types": meta["property_types"],
                "guests": [1, 2], "beds": [1, 2], "bathrooms": [1, 1.5, 2], "min_nights": [1, 30],
                "amenities": list(Amenities.model_fields)}

    @app.post("/predict", response_model=Prediction, dependencies=[Depends(require_key)])
    def predict(listing: Listing):
        started = time.perf_counter()
        row = to_row(listing, meta)
        price = min(max(float(model.predict(row)[0]), MIN_PRICE_EUR), MAX_PRICE_EUR)
        raw_low, raw_high = band(price_range, price)
        low = min(price, max(MIN_PRICE_EUR, raw_low))
        high = max(price, min(MAX_PRICE_EUR, raw_high))
        log_event("prediction", neighbourhood=listing.neighbourhood, studio=listing.studio,
                  min_nights=listing.min_nights, price_eur=round(price), model_sha256=model_sha[:12],
                  latency_ms=round((time.perf_counter() - started) * 1000, 1))
        return Prediction(price_eur=round(price), range_eur=PriceRange(low=round(low), high=round(high)), note=NOTE)

    return app
