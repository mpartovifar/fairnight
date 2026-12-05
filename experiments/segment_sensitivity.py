"""Experiment (not part of the released model): does the result depend on how the segment is drawn?

The README and the model card show the guest-rating threshold as a sensitivity check. This adds the other two
choices that narrow the audience: the distance from Puerta del Sol (1.3 km) and the "small apartment" rule
(up to 2 guests and 1 bedroom). For each variant the table is rebuilt with the same code, and the final model
type (LightGBM, with the hyperparameters of the released model) is compared with the neighbourhood-median baseline
by 5-fold cross-validation on the training part of a random 80/20 split (seed 42). The test part is not used.

Needs data/raw (see README). Run from the repo root:
    python -m experiments.segment_sensitivity
Writes models/segment-sensitivity.csv."""
import warnings

import joblib
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.base import clone
from sklearn.model_selection import cross_val_predict

from src import data_processing as dp
from src import training as tr
from src.baseline import NeighbourhoodMedian

warnings.filterwarnings("ignore")

VARIANTS = {
    "Released segment (1.3 km, up to 2 guests and 1 bedroom, rating 4+)": {},
    "Radius 2.0 km": {"max_dist_km": 2.0},
    "Radius 3.0 km": {"max_dist_km": 3.0},
    "All of Madrid (no radius)": {"max_dist_km": None},
    "Up to 4 guests and 2 bedrooms": {"max_guests": 4, "max_bedrooms": 2},
    "No size limit (all entire homes)": {"max_guests": None, "max_bedrooms": None},
    "Radius 3.0 km and up to 4 guests, 2 bedrooms": {"max_dist_km": 3.0, "max_guests": 4, "max_bedrooms": 2},
}


def evaluate(table: pd.DataFrame, model) -> dict:
    """Cross-validated MAE of the model and of the baseline on the training part, and their paired difference."""
    train, _ = tr.split_data(table)
    X, y = tr.split_xy(train)
    y = y.to_numpy()
    err_model = np.abs(y - cross_val_predict(clone(model), X, y, cv=tr.cv_splitter()))
    err_base = np.abs(y - cross_val_predict(NeighbourhoodMedian(), X, y, cv=tr.cv_splitter()))
    gain = err_base - err_model
    return {"rows": len(table), "train_rows": len(train), "neighbourhoods": table["neighbourhood"].nunique(),
            "median_price_eur": float(np.median(y)), "cv_mae_model": float(err_model.mean()),
            "cv_mae_baseline": float(err_base.mean()),
            "gain_eur": float(gain.mean()), "gain_pct": float(100 * gain.mean() / err_base.mean()),
            "wilcoxon_p": float(stats.wilcoxon(err_base, err_model).pvalue)}


def main():
    raw = pd.read_csv(dp.RAW_PATH, low_memory=False)
    location = dp.neighbourhood_location_score(raw)
    metro = dp.load_metro()
    model = joblib.load(tr.MODELS_DIR / "final-model.pkl")
    rows = []
    for name, options in VARIANTS.items():
        segment = dp.select_segment(raw, log=lambda m: None, **options)
        table = dp.engineer_features(segment, location, metro, raw)
        rows.append({"variant": name, **evaluate(table, model)})
        print(name, {k: round(v, 2) if isinstance(v, float) else v for k, v in rows[-1].items() if k != "variant"})
    out = pd.DataFrame(rows).round(3)
    out.to_csv(tr.MODELS_DIR / "segment-sensitivity.csv", index=False)
    print()
    print(out.drop(columns=["train_rows"]).to_string(index=False))


if __name__ == "__main__":
    main()
