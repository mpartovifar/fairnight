import json
from pathlib import Path

import numpy as np
import pytest

from src import prediction_range as pr

MODELS = Path(__file__).resolve().parents[1] / "models"


def _heteroscedastic(n=4000, seed=0):
    rng = np.random.default_rng(seed)
    pred = rng.uniform(80, 300, n)
    resid = rng.normal(0, 10 + 0.2 * pred)  # the error grows with the price
    return pred, resid


def test_fit_scale_finds_a_growing_error_and_keeps_the_target_coverage():
    pred, resid = _heteroscedastic()
    fit = pr.fit_scale(pred, resid)
    assert fit["scale_slope"] > 0 and fit["lower_z"] < 0 < fit["upper_z"]
    low, high = pr.interval({"lower_residual": 0, "upper_residual": 0, **fit}, pred)
    inside = (pred + resid >= low) & (pred + resid <= high)
    assert inside.mean() == pytest.approx(0.8, abs=0.02)
    cheap, dear = pred < 130, pred > 250
    assert inside[cheap].mean() == pytest.approx(0.8, abs=0.06)  # the same share inside at both ends
    assert inside[dear].mean() == pytest.approx(0.8, abs=0.06)


def test_the_band_is_wider_for_a_higher_price_and_always_positive():
    pred, resid = _heteroscedastic()
    price_range = pr.fit_scale(pred, resid)
    low, high = pr.interval(price_range, np.array([50.0, 100.0, 200.0, 400.0]))
    width = high - low
    assert (width > 0).all() and (np.diff(width) > 0).all()


def test_an_old_range_file_falls_back_to_the_fixed_band():
    low, high = pr.interval({"lower_residual": -50.0, "upper_residual": 60.0}, np.array([100.0, 200.0]))
    assert low.tolist() == [50.0, 150.0] and high.tolist() == [160.0, 260.0]
    assert not pr.has_conditional({"lower_residual": -50.0, "upper_residual": 60.0})


def test_the_committed_range_is_conditional_and_centred_on_the_fixed_band():
    price_range = json.loads((MODELS / "prediction-range.json").read_text(encoding="utf-8"))
    assert pr.has_conditional(price_range)
    low, high = pr.interval(price_range, np.array([100.0, 150.0, 250.0]))
    assert (np.diff(high - low) > 0).all()
    fixed = price_range["upper_residual"] - price_range["lower_residual"]
    assert (high - low)[1] == pytest.approx(fixed, rel=0.2)  # near the middle, the two bands agree


def _load(path: Path, name: str):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("path", ["examples/flask-api/app.py", "examples/fastapi-api/app.py"])
def test_the_standalone_copies_of_the_band_agree_with_the_library(path):
    pytest.importorskip("flask" if "flask" in path else "fastapi")
    module = _load(MODELS.parent / path, "copy_" + path.split("/")[1].replace("-", "_"))
    price_range = json.loads((MODELS / "prediction-range.json").read_text(encoding="utf-8"))
    for price in (60.0, 120.0, 180.0, 290.0):
        want = pr.interval(price_range, price)
        assert module.band(price_range, price) == pytest.approx((float(want[0]), float(want[1])))
    fixed = {"lower_residual": -10.0, "upper_residual": 12.0}
    assert module.band(fixed, 100.0) == (90.0, 112.0)
