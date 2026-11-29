"""Naive baseline: predict the median price of the listing's neighbourhood.

Lives in its own module (not in a script) so pickled models can be loaded
from anywhere, including the Streamlit app.
"""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin


class NeighbourhoodMedian(BaseEstimator, RegressorMixin):
    """Predict the training median price of each neighbourhood (global median if unseen)."""

    def fit(self, X: pd.DataFrame, y):
        y = pd.Series(np.asarray(y, dtype=float), index=X["neighbourhood"].to_numpy())
        self.global_median_ = float(y.median())
        self.medians_ = y.groupby(level=0).median().to_dict()
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return X["neighbourhood"].map(self.medians_).fillna(self.global_median_).to_numpy(dtype=float)
