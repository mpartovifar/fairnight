"""Experiment (not part of the released model): model the price LEVEL explicitly.

The target becomes price / market index of the snapshot, and the prediction is rescaled by the index of the
snapshot being predicted. Compared with predicting euros directly ("A"), on brand-new listings of another
snapshot, with the neighbourhood-median baseline adjusted in the same way. See MODEL_CARD.md.

Needs the three Madrid snapshots in data/raw (see README). Run from the repo root:
    python -m experiments.level_shift
Reads data/raw only; writes nothing."""
import warnings

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from scipy import stats
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import Pipeline

from src import data_processing as dp
from src import evaluation as ev
from src import training as tr
from src.baseline import NeighbourhoodMedian

warnings.filterwarnings("ignore")
PARAMS = {"n_estimators": 200, "learning_rate": 0.03, "num_leaves": 15, "min_child_samples": 20,
          "random_state": 42, "n_jobs": 1, "verbose": -1}
SNAPS = {"Mar": "data/raw/snapshots/2026-03-24/listings.csv.gz",
         "Jun": "data/raw/snapshots/2026-06-20/listings.csv.gz",
         "Sep": "data/raw/listings.csv.gz"}


def market_index(raw):
    """Median quoted price of ALL small entire homes in the whole Madrid file (before the central, rating and
    activity filters). It is market data a user of the model can read from a fresh snapshot, with no labels
    of the listings being predicted. Price-quote stays are limited to <= 14 nights like the pipeline."""
    d = raw.copy()
    d["p"] = dp.parse_price(d["price"])
    nights = (pd.to_datetime(d["price_quote_checkout_date"]) - pd.to_datetime(d["price_quote_checkin_date"])).dt.days
    d = d[(d.room_type == "Entire home/apt") & (d.accommodates <= 2) & (nights <= dp.MAX_QUOTE_NIGHTS)
          & d.p.between(dp.PRICE_MIN, dp.PRICE_MAX)]
    return float(d.p.median()), len(d)


T, LEVEL = {}, {}
for k, p in SNAPS.items():
    raw = pd.read_csv(p, low_memory=False)
    seg = dp.select_segment(raw, log=lambda m: None)
    T[k] = dp.engineer_features(seg, dp.neighbourhood_location_score(raw), dp.load_metro(dp.METRO_PATH), raw)
    LEVEL[k], n = market_index(raw)
    print(f"{k}: segment median {T[k].price_eur.median():6.1f}   market index {LEVEL[k]:6.1f} (from {n} listings)")
print(f"   index ratios: Jun/Mar {LEVEL['Jun'] / LEVEL['Mar']:.3f}  Sep/Jun {LEVEL['Sep'] / LEVEL['Jun']:.3f}   "
      f"segment ratios: Jun/Mar {T['Jun'].price_eur.median() / T['Mar'].price_eur.median():.3f}  "
      f"Sep/Jun {T['Sep'].price_eur.median() / T['Jun'].price_eur.median():.3f}")


def X_of(df):
    return df.drop(columns=tr.DROP)


def make(X):
    return Pipeline([("prep", tr.build_preprocessor(X, False)), ("model", LGBMRegressor(**PARAMS))])


def run(train, test, test_level, mode):
    """train carries a 'level' column. mode 'raw': predict EUR. mode 'rel': predict price/level, rescale.
    Returns prediction and the (lower, upper) 10/90% out-of-fold residual range in EUR for the test level."""
    lvl_te = test_level
    scale_tr = train["level"].to_numpy() if mode == "rel" else np.ones(len(train))
    y = train.price_eur.to_numpy() / scale_tr
    Xtr, Xte = X_of(train), X_of(test)
    pred = make(Xtr).fit(Xtr, y).predict(Xte) * (lvl_te if mode == "rel" else 1)
    oof = cross_val_predict(make(Xtr), Xtr, y, cv=GroupKFold(5), groups=train["id"])
    r = (y - oof) * (lvl_te if mode == "rel" else 1)  # relative residuals scale with the test level
    return pred, (np.quantile(r, 0.10), np.quantile(r, 0.90))


def baseline(train, test, mode, test_level):
    if mode == "raw":
        return NeighbourhoodMedian().fit(train, train.price_eur).predict(test)
    rel = train.price_eur.to_numpy() / train["level"].to_numpy()
    return NeighbourhoodMedian().fit(train, rel).predict(test) * test_level


def report(label, y, pred, base, rng):
    y, pred, base = map(np.asarray, (y, pred, base))
    ae, be = np.abs(y - pred), np.abs(y - base)
    lo, hi = ev.bootstrap_mae_ci(y, pred)
    inside = ((y - pred) >= rng[0]) & ((y - pred) <= rng[1])
    p = stats.wilcoxon(be, ae, alternative="greater").pvalue if np.any(be != ae) else float("nan")
    print(f"  {label:34s} MAE={ae.mean():5.1f} [{lo:4.1f},{hi:4.1f}]  baseline={be.mean():5.1f}  "
          f"gain={be.mean() - ae.mean():+4.1f} ({(1 - ae.mean() / be.mean()) * 100:+4.1f}%) p={p:.3f}  "
          f"mean err={np.mean(y - pred):+5.1f}  cover={inside.mean() * 100:3.0f}%")
    return ae.mean(), (1 - ae.mean() / be.mean())


for k in T:
    T[k] = T[k].assign(level=LEVEL[k])

SCEN = [("Sep <- Jun", ["Jun"], "Sep"), ("Sep <- Mar", ["Mar"], "Sep"), ("Sep <- Mar+Jun", ["Mar", "Jun"], "Sep"),
        ("Jun <- Mar", ["Mar"], "Jun"),
        ("[backward] Jun <- Sep", ["Sep"], "Jun"), ("[backward] Mar <- Jun", ["Jun"], "Mar"),
        ("[backward] Mar <- Jun+Sep", ["Jun", "Sep"], "Mar")]
summary = []
for name, srcs, tgt in SCEN:
    test = T[tgt]
    other_ids = set().union(*[set(T[s]["id"]) for s in srcs])
    test = test[~test["id"].isin(other_ids)]  # brand-new listings only
    train = pd.concat([T[s] for s in srcs])
    train = train[~train["id"].isin(set(test["id"]))]
    print(f"\n{name}: test = {len(test)} brand-new {tgt} listings, train rows {len(train)}")
    for label, mode in [("A raw EUR (current approach)", "raw"), ("B level-adjusted (market index)", "rel")]:
        pred, rng = run(train, test, LEVEL[tgt], mode)
        b = baseline(train, test, mode, LEVEL[tgt])
        mae, gain = report(label, test.price_eur, pred, b, rng)
        summary.append((name, label[0], mae, gain))

print("\n=== Summary: MAE by scenario ===")
tab = pd.DataFrame(summary, columns=["scenario", "v", "mae", "gain"]).pivot(index="scenario", columns="v", values="mae")
print(tab.round(1).to_string())
