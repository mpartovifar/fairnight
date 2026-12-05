"""Experiment (not part of the released model): replace the amenity dummies with a few PCA components.

The model has ten yes/no amenity columns. A principal-component analysis fitted on the TRAINING rows only, inside
every cross-validation fold, turns them into 1 to 3 "amenity index" columns, so the model has fewer parameters to
learn from about 1,000 rows and each component can be described to a host. LightGBM keeps the hyperparameters of the
released model. Two checks, both on the training part of the usual 80/20 split (the test part is not used):
5-fold CV, repeated with five seeds, and leave-one-neighbourhood-out (does the index travel to an unseen area?).

Needs data/processed (make data) and models/. Run from the repo root:
    python -m experiments.amenity_index
Writes models/amenity-index.csv."""
import warnings

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.base import BaseEstimator, TransformerMixin, clone
from sklearn.decomposition import PCA
from sklearn.model_selection import KFold, LeaveOneGroupOut, cross_val_predict
from sklearn.pipeline import Pipeline

from src import training as tr

warnings.filterwarnings("ignore")
SEEDS = (42, 1, 2, 3, 4)


class AmenityIndex(BaseEstimator, TransformerMixin):
    """Replace the has_* columns by their first k principal components (fitted on the rows it is given)."""

    def __init__(self, k: int = 1):
        self.k = k

    def fit(self, X, y=None):
        self.cols_ = [c for c in X.columns if c.startswith("has_")]
        self.pca_ = PCA(n_components=self.k, random_state=0).fit(X[self.cols_].astype(float))
        return self

    def transform(self, X):
        parts = self.pca_.transform(X[self.cols_].astype(float))
        out = X.drop(columns=self.cols_).copy()
        for i in range(self.k):
            out[f"amenity_index_{i + 1}"] = parts[:, i]
        return out


def make_pipeline(X: pd.DataFrame, params: dict, k: int | None):
    """k=None keeps the dummies (the released design); otherwise they become k components."""
    # only the column layout is taken from this fit; the PCA itself is refitted inside every fold
    shaped = AmenityIndex(k).fit(X).transform(X) if k else X
    steps = [("prep", tr.build_preprocessor(shaped, scale=False)), ("model", LGBMRegressor(**params))]
    return Pipeline([("index", AmenityIndex(k)), *steps]) if k else Pipeline(steps)


def main():
    train, _ = tr.split_data(tr.load_table())
    X, y = tr.split_xy(train)
    y = y.to_numpy()
    params = joblib.load(tr.MODELS_DIR / "final-model.pkl").named_steps["model"].get_params()
    groups = train["neighbourhood"].to_numpy()
    rows = []
    for label, k in (("10 amenity dummies (released)", None), ("1 component", 1), ("2 components", 2),
                     ("3 components", 3)):
        pipe = make_pipeline(X, params, k)
        cv = [np.abs(y - cross_val_predict(clone(pipe), X, y, cv=KFold(5, shuffle=True, random_state=s))).mean()
              for s in SEEDS]
        lono = np.abs(y - cross_val_predict(clone(pipe), X, y, cv=LeaveOneGroupOut(), groups=groups)).mean()
        rows.append({"features": label, "cv_mae": np.mean(cv), "cv_mae_sd_over_seeds": np.std(cv, ddof=1),
                     "lono_mae": lono})
        print(rows[-1])
    out = pd.DataFrame(rows).round(3)
    pca = PCA(n_components=3, random_state=0).fit(X[[c for c in X.columns if c.startswith("has_")]].astype(float))
    print("variance explained by the first three components:", pca.explained_variance_ratio_.round(3))
    out["variance_explained_total"] = [np.nan, *np.cumsum(pca.explained_variance_ratio_).round(3)]
    out.to_csv(tr.MODELS_DIR / "amenity-index.csv", index=False)
    print(out.to_string(index=False))
    loadings = pd.Series(pca.components_[0], index=[c for c in X.columns if c.startswith("has_")]).round(2)
    print("loadings of component 1:\n", loadings.sort_values().to_string())


if __name__ == "__main__":
    main()
