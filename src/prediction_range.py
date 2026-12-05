"""The typical range around a predicted price.

The band is not the same width for every listing. Its half-width follows the size of the model's past errors at
that predicted price: a straight line fitted to the absolute out-of-fold residuals of the training data against
the predicted price (the "scale"), and the 10% and 90% quantiles of the residuals divided by that scale. The same
number of listings fall inside the range at every price level (checked in the model card), and the band is a little
narrower for modest apartments and a little wider for large ones.

prediction-range.json also keeps the fixed band (lower_residual, upper_residual) as a reference and for code that
only needs one number. The fixed band is the average of the conditional one.
"""
import numpy as np

SCALE_KEYS = ("scale_intercept", "scale_slope", "scale_floor", "lower_z", "upper_z")


def fit_scale(pred, resid, quantiles=(0.10, 0.90)) -> dict:
    """Fit the error scale and the standardised quantiles on out-of-fold predictions and residuals."""
    pred, resid = np.asarray(pred, dtype=float), np.asarray(resid, dtype=float)
    slope, intercept = np.polyfit(pred, np.abs(resid), 1)
    floor = 0.5 * float(np.mean(np.abs(resid)))  # keeps the band positive for any price
    scale = np.maximum(slope * pred + intercept, floor)
    lo, hi = np.quantile(resid / scale, quantiles)
    return {"scale_intercept": float(intercept), "scale_slope": float(slope), "scale_floor": floor,
            "lower_z": float(lo), "upper_z": float(hi)}


def has_conditional(price_range: dict) -> bool:
    return all(k in price_range for k in SCALE_KEYS)


def interval(price_range: dict, pred):
    """(low, high) around the predicted price(s), in EUR. Falls back to the fixed band for old range files."""
    pred = np.asarray(pred, dtype=float)
    if not has_conditional(price_range):
        return pred + price_range["lower_residual"], pred + price_range["upper_residual"]
    scale = np.maximum(price_range["scale_slope"] * pred + price_range["scale_intercept"],
                       price_range["scale_floor"])
    return pred + price_range["lower_z"] * scale, pred + price_range["upper_z"] * scale
