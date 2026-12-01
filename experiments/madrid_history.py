"""Experiment (not part of the released model): do more Madrid snapshots or extra location features help?

E0/E1 add earlier snapshots to the training data, E2 predicts brand-new September listings from earlier
snapshots, E3 adds distance and density features, E4 is a learning curve. See MODEL_CARD.md.

Needs the three Madrid snapshots in data/raw (see README). Run from the repo root:
    python -m experiments.madrid_history
Reads data/raw only; writes nothing."""
import warnings

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from scipy import stats
from sklearn.model_selection import GroupKFold, RepeatedKFold, cross_val_predict
from sklearn.pipeline import Pipeline

from src import data_processing as dp
from src import evaluation as ev
from src import training as tr
from src.baseline import NeighbourhoodMedian

warnings.filterwarnings("ignore")
PARAMS = {"n_estimators": 200, "learning_rate": 0.03, "num_leaves": 15, "min_child_samples": 20,
          "random_state": 42, "n_jobs": 1, "verbose": -1}
SNAPS = {"2026-03-24": ("data/raw/snapshots/2026-03-24/listings.csv.gz", 0),
         "2026-06-20": ("data/raw/snapshots/2026-06-20/listings.csv.gz", 3),
         "2026-09-17": ("data/raw/listings.csv.gz", 6)}
EXTRA = ["dist_center_km", "dist_metro_km", "dist_landmark_km", "listing_density"]
LATLON = ["latitude", "longitude"]


def build(path, month):
    raw = pd.read_csv(path, low_memory=False)
    seg = dp.select_segment(raw, log=lambda m: None)
    t = dp.engineer_features(seg, dp.neighbourhood_location_score(raw), dp.load_metro(dp.METRO_PATH), raw)
    t["snap_month"] = month
    return t


T = {k: build(p, m) for k, (p, m) in SNAPS.items()}
for k, v in T.items():
    print(k, len(v), "median price", v.price_eur.median())
cur = T["2026-09-17"]


def feats(df, extra=(), snap=False):
    drop = [c for c in tr.DROP if c not in extra]
    X = df.drop(columns=drop + ([] if snap else ["snap_month"]), errors="ignore")
    return X


def make(X):
    return Pipeline([("prep", tr.build_preprocessor(X, False)), ("model", LGBMRegressor(**PARAMS))])


def fit_predict(train, test, extra=(), snap=False):
    Xtr, Xte = feats(train, extra, snap), feats(test, extra, snap)
    m = make(Xtr).fit(Xtr, train.price_eur)
    return m.predict(Xte)


def oof_range(train, extra=(), snap=False):
    """10th/90th percentile of out-of-fold residuals (how the demo builds its range), grouped by listing id."""
    X = feats(train, extra, snap)
    pred = cross_val_predict(make(X), X, train.price_eur, cv=GroupKFold(5), groups=train["id"])
    r = train.price_eur.to_numpy() - pred
    return np.quantile(r, 0.10), np.quantile(r, 0.90)


def summarise(name, y, pred, base, rng):
    y, pred, base = map(np.asarray, (y, pred, base))
    ae, be = np.abs(y - pred), np.abs(y - base)
    lo, hi = ev.bootstrap_mae_ci(y, pred)
    inside = ((y - pred) >= rng[0]) & ((y - pred) <= rng[1])
    p = stats.wilcoxon(be, ae, alternative="greater").pvalue if np.any(be != ae) else float("nan")
    print(f"{name:42s} n={len(y):4d} MAE={ae.mean():5.1f} [{lo:4.1f},{hi:4.1f}]  baseline={be.mean():5.1f}  "
          f"gain={(be.mean() - ae.mean()):+4.1f} ({(1 - ae.mean() / be.mean()) * 100:+4.1f}%) p={p:.3f}  "
          f"mean err={np.mean(y - pred):+5.1f}  coverage={inside.mean() * 100:4.0f}%")


print("\n=== E0/E1: same September test split (seed 42); more history in training ===")
train, test = tr.split_data(cur)
test_ids = set(test["id"])
base_sep = NeighbourhoodMedian().fit(train, train.price_eur).predict(test)
rng0 = oof_range(train)
summarise("E0 Sept-train only (current setup)", test.price_eur, fit_predict(train, test), base_sep, rng0)
hist = pd.concat([T["2026-03-24"], T["2026-06-20"]])
hist = hist[~hist["id"].isin(test_ids)]  # never train on a listing that is in the test set, in any snapshot
for snap in (False, True):
    stacked = pd.concat([train, hist])
    tag = "with snapshot month" if snap else "no snapshot feature"
    summarise(f"E1 + Mar/Jun history, {tag}", test.price_eur, fit_predict(stacked, test, snap=snap), base_sep,
              oof_range(stacked, snap=snap))
print(f"   (history added {len(hist)} rows; {hist['id'].nunique()} distinct listings, "
      f"{len(set(hist['id']) - set(train['id']))} of them not in the September train set)")

print("\n=== E2: forward in time, brand-new September listings (not in any earlier snapshot) ===")
early_ids = set(T["2026-03-24"]["id"]) | set(T["2026-06-20"]["id"])
new = cur[~cur["id"].isin(early_ids)]
print("   new September listings:", len(new))
for label, trn, snap in [("Jun only", T["2026-06-20"], False), ("Mar only", T["2026-03-24"], False),
                         ("Mar+Jun, no snapshot feature", pd.concat([T["2026-03-24"], T["2026-06-20"]]), False),
                         ("Mar+Jun, with snapshot month", pd.concat([T["2026-03-24"], T["2026-06-20"]]), True)]:
    trn = trn[~trn["id"].isin(set(new["id"]))]
    b = NeighbourhoodMedian().fit(trn, trn.price_eur).predict(new)
    summarise(f"E2 train on {label}", new.price_eur, fit_predict(trn, new, snap=snap), b, oof_range(trn, snap=snap))

print("\n=== E3: extra location features (repeated 5-fold CV on September train; test set untouched) ===")
res = {}
for label, extra in [("19 current features", ()), ("+ distances & density", EXTRA),
                     ("+ distances, density, lat/lon", EXTRA + LATLON)]:
    X, y = feats(train, extra), train.price_eur
    maes = []
    for tri, vai in RepeatedKFold(n_splits=5, n_repeats=4, random_state=42).split(X):
        m = make(X).fit(X.iloc[tri], y.iloc[tri])
        maes.append(np.abs(y.iloc[vai] - m.predict(X.iloc[vai])).mean())
    res[label] = np.array(maes)
    ptest = fit_predict(train, test, extra)
    test_mae = np.abs(test.price_eur - ptest).mean()
    print(f"{label:34s} CV MAE={np.mean(maes):5.2f} (sd of folds {np.std(maes):.2f})  test MAE={test_mae:5.2f}")
d = res["+ distances & density"] - res["19 current features"]
print(f"   paired fold difference (distances - current): {d.mean():+.2f} EUR, "
      f"t-test p={stats.ttest_1samp(d, 0).pvalue:.2f}  (folds are not independent, so read loosely)")

print("\n=== E4: learning curve on September (test MAE vs training size, 10 random subsamples) ===")
rs = np.random.RandomState(0)
for frac in (0.2, 0.4, 0.6, 0.8, 1.0):
    maes = []
    for _ in range(10):
        sub = train.sample(frac=frac, random_state=int(rs.randint(1e6)))
        maes.append(np.abs(test.price_eur - fit_predict(sub, test)).mean())
    print(f"  {frac * 100:3.0f}% of train ({int(len(train) * frac):4d} rows): "
          f"test MAE {np.mean(maes):5.2f} +- {np.std(maes):.2f}")
