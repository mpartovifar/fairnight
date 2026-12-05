# Model card: Madrid Airbnb price helper

Format after *Model Cards for Model Reporting* (Mitchell et al., 2019). Numbers come from the executed notebook `notebooks/03-training-evaluation.ipynb` and from `models/test-results.csv` and `models/test-by-group.csv`, which `python -m src.evaluation` regenerates.

## Model details

- **What it is:** a regression model that suggests a nightly price, and a typical range, for a small apartment in central Madrid.
- **Version and date:** 1.0, 29 November 2026.
- **Developer:** Michael Arman Partovifar (individual project).
- **Model type:** a scikit-learn `Pipeline` (median imputation, one-hot encoding, then a LightGBM regressor with 200 trees, learning rate 0.03, 15 leaves and at least 20 samples per leaf). Chosen by 5-fold cross-validated MAE from six model families (Ridge, KNN, Random Forest, Gradient Boosting, XGBoost, LightGBM); the six are not clearly different (their cross-validation intervals overlap, a rough check and not a formal test).
- **Files:** `models/final-model.pkl` (the model), `models/prediction-range.json` (the range), `models/app-metadata.json` (what the demo needs).
- **Licence:** MIT for the code and the model files. The model was trained on data licensed CC BY 4.0, so credit Inside Airbnb (see `DATA_NOTICE.md`).
- **How to cite:** see `CITATION.cff`.

## Intended use

- **Primary use:** help a **first-time host** of a **small studio or one-bedroom apartment (up to 2 guests) within about a 20-minute walk of Puerta del Sol** pick a sensible starting price, by showing what comparable active, well-rated listings charged in September 2026.
- **Primary users:** prospective hosts, or anyone building a demo of price support.
- **Out of scope** (do not use it for):
  - other cities, outer districts, larger apartments, private rooms or hotels;
  - stays longer than two weeks, or any season other than the one in the data;
  - automatic pricing without a person checking the result, or as a guarantee of bookings or income;
  - judging neighbourhoods, hosts or guests, or any safety or quality ranking of areas;
  - legal, tax or investment decisions.
- The demo enforces the scope: it shows the six covered neighbourhoods and refuses any other area with no price.

## Factors

- **Inputs (19):** neighbourhood (6 in the demo) and the area's average guest location rating; property type; guests; bedrooms and a studio flag; beds; bathrooms; minimum nights; 10 amenity flags (Wi-Fi, kitchen, air conditioning, heating, washer, elevator, TV, workspace, dishwasher, self check-in).
- **Not used on purpose:** reviews and ratings of the listing, host history, exact coordinates, distances, photos and text. A new host has no reviews, and coordinates are not available in the demo.
- **Groups reported:** neighbourhood, studio versus one-bedroom, and predicted-price level. No personal or demographic attributes exist in the model or the data it uses.

## Metrics

- **Primary: mean absolute error (MAE) in EUR per night.** It is easy to explain to a host. RMSE and R² are secondary.
- **Baseline:** predict the median price of the listing's neighbourhood.
- **Range:** 10th to 90th percentile of out-of-fold residuals on the training data, with a width that follows the predicted price (about 99 EUR wide at a predicted 110 EUR, 111 EUR at 150 and 126 EUR at 200; the fixed band is -52.6 to +65.1 EUR, 118 EUR wide), meant to cover about 8 in 10 listings.

## Evaluation data

242 listings (20% of 1,209), chosen at random with seed 42 and not used for training, tuning or model choice. Same population as the training data: central, active (a review in the last year), rated 4 stars or more, and a price quote for a stay of up to 14 nights.

## Training data

967 listings from Inside Airbnb (Madrid, collected 17 September 2026), filtered to entire homes for up to 2 guests with at most 1 bedroom, price 20 to 300 EUR, active, rated at least 4.0, within 1.3 km of Puerta del Sol. The full funnel (23,109 to 1,209 listings) is in `notebooks/02-cleaning-eda.ipynb`. The price is a quoted price for a particular stay, not a price actually paid.

Two features are prepared on the whole table before the split, without using price: `location_score` (the mean guest location rating of the neighbourhood, taken from all 23,109 Madrid listings, which include the test listings) and the grouping of rare property types into "Other". Neither uses the target, so neither can leak the price; a stricter protocol would fit them on the training listings only.

## Quantitative analyses

**Overall, on the 242 unseen listings:**

| | MAE (EUR per night) | 95% interval |
|---|---|---|
| This model (LightGBM) | **33.2** | 30.0 to 36.8 |
| Baseline (neighbourhood median) | 36.2 | 32.8 to 40.1 |

The gain is 3.0 EUR (8.4%), paired Wilcoxon p = 0.008. RMSE is 42.9 EUR and R² about 0.13. The range covered 85% of the test listings.

**By group** (groups with fewer than 25 test listings are left out here because the numbers are too noisy; all groups are in `models/test-by-group.csv`):

| Group | n | MAE (EUR) | Bias (EUR) | Range coverage |
|---|---|---|---|---|
| Embajadores | 72 | 33.2 | +5.1 | 83% |
| Universidad | 49 | 36.4 | +4.9 | 88% |
| Cortes | 31 | 38.5 | -7.3 | 77% |
| Palacio | 31 | 27.3 | +1.6 | 87% |
| Justicia | 27 | 33.9 | -0.2 | 85% |
| Sol | 26 | 26.2 | -5.6 | 92% |
| One bedroom | 189 | 33.5 | +4.7 | 85% |
| Studio | 53 | 32.3 | -11.4 | 85% |
| Predicted price: low third | 81 | 31.2 | +4.9 | 88% |
| Predicted price: middle third | 80 | 31.0 | +5.5 | 85% |
| Predicted price: high third | 81 | 37.3 | -6.8 | 83% |

*Bias is the mean of (actual minus predicted): a negative number means the model **over**-predicts.*

What this shows:
- **Studios are over-predicted by about 11 EUR on average.**
- **Errors are larger for expensive listings, and the range may be less reliable there.** With the price-dependent range, coverage is 83% for the top third of predictions against 88% for the bottom third (95% intervals 73 to 89% and 79 to 93%), so the gap is smaller than with the earlier fixed band (80% against 89%), but the intervals overlap, so this is suggestive, not established. The residuals correlate with the actual price (Spearman 0.85): the model overestimates cheap listings and underestimates expensive ones.
- Cortes has the largest error and the lowest range coverage (77%, 95% interval 60 to 89%, 31 listings), which is not distinguishable from the other neighbourhoods (p = 0.28).
- Each group has few listings, so differences between neighbourhoods are suggestive, not established.

## Range uncertainty

The demo's typical range **depends on the predicted price**. It is the 10th to 90th percentile of out-of-fold errors on the training data, so it aims at 80% coverage, but the errors are first divided by a scale that grows with the predicted price (a straight line fitted to the absolute out-of-fold errors: about 20.7 EUR plus 0.096 per EUR of predicted price, with a floor of 18.5 EUR). The band is therefore a little narrower for a modest apartment and a little wider for a large one: about 110 EUR wide in the lowest third of predictions, 118 EUR in the middle and 126 EUR in the highest. The fixed band used earlier (-52.6 to +65.1 EUR, 117.7 EUR wide) is still stored in `models/prediction-range.json` as a reference. On the 242 test listings the range covered 85% (95% interval 80 to 89%), consistent with the aim.

**How the method was chosen (training data only, the test set stayed sealed).** The errors of this model grow only weakly with the predicted price (correlation between the absolute error and the predicted price: 0.09), so the gain is modest. Four bands were compared by calibrating on four folds of out-of-fold residuals and checking coverage on the fifth, repeated 20 times:

| Band | Coverage, low / mid / high third | Width, low / mid / high third (EUR) |
|---|---|---|
| Fixed (before) | 84 / 79 / 77% | 117 / 117 / 117 |
| Proportional to the price | 76 / 78 / 85% | 99 / 117 / 138 |
| Three bins by predicted price | 79 / 79 / 79% | 111 / 117 / 120 |
| **Scaled by a fitted line (used)** | 81 / 78 / 80% | 109 / 117 / 126 |

The proportional band swings too far the other way. The three-bin band has the most even coverage but jumps at the bin edges, so the smooth scaled band was used; its coverage stays within 2 points of 80% in every third.

Coverage by group on the test set, with a 95% Wilson interval (groups with fewer than 25 test listings are in `models/test-by-group.csv`, flagged `small_group`):

| Group | n | Inside the range | Coverage | 95% interval | Mean width (EUR) |
|---|---|---|---|---|---|
| All test listings | 242 | 206 | 85% | 80 to 89% | 118 |
| Embajadores | 72 | 60 | 83% | 73 to 90% | 114 |
| Universidad | 49 | 43 | 88% | 76 to 94% | 118 |
| Cortes | 31 | 24 | 77% | 60 to 89% | 121 |
| Palacio | 31 | 27 | 87% | 71 to 95% | 119 |
| Justicia | 27 | 23 | 85% | 68 to 94% | 119 |
| Sol | 26 | 24 | 92% | 76 to 98% | 122 |
| One-bedroom apartments | 189 | 161 | 85% | 79 to 90% | 119 |
| Studios | 53 | 45 | 85% | 73 to 92% | 116 |
| Predicted price: low third | 81 | 71 | 88% | 79 to 93% | 110 |
| Predicted price: middle third | 80 | 68 | 85% | 76 to 91% | 118 |
| Predicted price: high third | 81 | 67 | 83% | 73 to 89% | 126 |

What this does and does not do. It makes the band depend on the predicted price, which is what the error pattern allows. It does not make the band depend on anything else: a single apartment can still be much cheaper or dearer than its prediction, and the range is still about 110 to 126 EUR wide, because the model explains little of the price (R² about 0.13). Intervals fitted separately for each segment (split conformal) were not tried.

## Spatial generalisation (unseen neighbourhoods)

The main test set is a random 20% of the listings, so every test listing is in a neighbourhood the model saw in training. To check what happens in a neighbourhood it has **not** seen, `python -m src.spatial` holds out one neighbourhood at a time, trains on all the others and predicts the held-out one. Hyperparameters are fixed to the ones from the main cross-validation; nothing is tuned. The table pools all 1,209 listings (train and test of the main split), so it is not comparable with the 33.2 EUR headline.

| Setting | MAE (EUR per night) | 95% interval |
|---|---|---|
| Random 5-fold split, LightGBM (neighbourhoods seen) | 36.7 | 35.2 to 38.3 |
| Random 5-fold split, neighbourhood median | 39.5 | 37.8 to 41.2 |
| Held-out neighbourhood, LightGBM | 39.2 | 37.6 to 40.8 |
| Held-out neighbourhood, LightGBM without the neighbourhood name | 40.0 | 38.5 to 41.6 |
| Held-out neighbourhood, Ridge | 38.9 | 37.3 to 40.6 |
| Held-out neighbourhood, median of all other listings | 40.3 | 38.7 to 42.1 |

What this shows:
- **The model is worse in a neighbourhood it has not seen:** the error is 2.4 EUR higher than with a random split (39.2 against 36.7 EUR; interval 1.4 to 3.2 EUR, resampling whole neighbourhoods). Part of its skill is specific to the neighbourhoods it was trained on.
- **It still beats a baseline that ignores location:** 1.1 EUR lower than the median of all other listings (interval 0.2 to 2.3 EUR resampling neighbourhoods; listing-level Wilcoxon p = 0.03). That is a smaller gain than the 2.7 EUR it has over the neighbourhood median in the random split.
- **LightGBM is no better than Ridge on unseen neighbourhoods** (39.2 against 38.9 EUR), in line with the models not being clearly different.

By neighbourhood (the six with at least 25 listings; five smaller ones are in `models/spatial-validation-by-neighbourhood.csv`, flagged `small_group`):

| Neighbourhood | n | Random split | Held out | Median of all others |
|---|---|---|---|---|
| Embajadores | 337 | 36.8 | 39.7 | 40.8 |
| Universidad | 242 | 38.3 | 40.8 | 40.4 |
| Palacio | 200 | 33.9 | 36.7 | 39.6 |
| Sol | 149 | 37.9 | 42.1 | 42.7 |
| Cortes | 132 | 39.0 | 40.1 | 40.9 |
| Justicia | 128 | 34.1 | 34.3 | 37.0 |

Five of the six beat the location-free baseline when held out; Universidad does not (40.8 against 40.4). Sol loses the most (37.9 to 42.1).

Limits of this check: all six neighbourhoods lie in the central core, so "unseen" means neighbouring areas, **not** outer districts or other cities. The hyperparameters came from a cross-validation that saw every neighbourhood, a small optimistic bias. With only six sizeable neighbourhoods the neighbourhood-level intervals are wide.

## Temporal generalisation (another snapshot)

The main test set is a random 20% of one snapshot. `python -m src.temporal` uses the Inside Airbnb Madrid snapshot of **20 June 2026**, built with the same filters and features (1,330 listings; median price 129 EUR against 163 EUR in September). Two directions, hyperparameters fixed, nothing tuned: the **frozen** September model predicting June listings it was not trained on, and the same model type **trained on June** predicting September. The price here is a quote for a stay starting around the snapshot date, so the level moves with the season and events.

| Scenario | n | MAE (EUR) | Neighbourhood median | Mean error | Range coverage |
|---|---|---|---|---|---|
| Frozen September model on June listings not in its training data | 503 | 49.2 (46.7 to 51.7) | 43.5 | -31.5 | 59% (55 to 63%) |
| Same, brand-new listings only | 288 | 50.5 (47.0 to 53.8) | 45.4 | -29.6 | 57% (51 to 62%) |
| Trained on June, tested on all September listings | 1,209 | 41.8 (39.9 to 43.8) | 48.4 | +31.2 | 73% (70 to 75%) |
| Trained on June, tested on September listings not in June | 167 | 44.8 (38.7 to 50.5) | 49.0 | +33.9 | 68% (60 to 74%) |
| Reference: random 5-fold split inside June | 1,330 | 32.2 (30.8 to 33.7) | 33.7 | | |
| Reference: random 5-fold split inside September | 1,209 | 36.7 (35.2 to 38.3) | 39.5 | | |

*Mean error is actual minus predicted: negative means the model over-predicts. The neighbourhood median is trained on the same data as the model in each row.*

What this shows:
- **The price level moved by about 30 EUR in three months, and a model fitted on one snapshot is off by about that much on the other** (it over-predicts in June, under-predicts in September). That is why the error is 42 to 50 EUR across snapshots, against 32 to 37 EUR inside one.
- **The model keeps some ranking skill** (Spearman 0.27 to 0.39 between predicted and actual price). After removing the average shift the error is 36.5 to 40.2 EUR, still above the in-snapshot error.
- **There is no consistent advantage over the neighbourhood median across time.** The frozen September model is worse than the median trained on the same data when predicting June (49.2 against 43.5 EUR), and better in the other direction (41.8 against 48.4 EUR, Wilcoxon p < 0.001). The gain measured on the September random split should not be assumed to hold at another time.
- **The typical range does not hold up when the level shifts:** it covered 57 to 73% of listings across snapshots (target 80%, 85% on the September test set).

**After adjusting for the price level.** The price level of a snapshot is measured by a market index: the median quoted price of all small entire homes (entire home, up to 2 guests, stay of up to 14 nights, 20 to 300 EUR) in the whole file, before the central, rating and activity filters. It was 123 EUR in June and 151 EUR in September 2026. It uses no price of the listings being scored. The scores below repeat each scenario after multiplying the model's prices, the baseline's prices and the typical range by index(target snapshot) / index(training snapshot): 0.82 for the frozen September model on June, 1.23 for the model trained on June. The unadjusted columns above are unchanged. `python -m src.temporal` writes both sets (the `adj_` columns of `models/temporal-validation.csv`).

| Scenario | n | MAE (EUR) | Neighbourhood median | Mean error | Range coverage |
|---|---|---|---|---|---|
| Frozen September model on June listings not in its training data | 503 | 36.5 (34.0 to 39.0) | 36.0 | +0.9 | 70% (66 to 74%) |
| Same, brand-new listings only | 288 | 39.2 (35.7 to 42.8) | 38.3 | +3.0 | 67% (61 to 72%) |
| Trained on June, tested on all September listings | 1,209 | 36.5 (35.0 to 38.0) | 39.5 | -0.1 | 84% (82 to 86%) |
| Trained on June, tested on September listings not in June | 167 | 40.1 (35.9 to 44.4) | 41.0 | +2.9 | 81% (75 to 87%) |

What the adjustment shows:
- **It removes the level bias:** the mean error falls from about -30 and +31 EUR to within 3 EUR, and the error from 42 to 50 EUR to 36 to 40 EUR, close to the 33 to 37 EUR inside one snapshot.
- **The range covers more:** 67 to 84% instead of 57 to 73%, closer to the 80% aim, though still below it in two of the four rows (70% and 67%).
- **The advantage over the neighbourhood median is small once the baseline is adjusted in the same way.** The frozen model is not better than the median (36.5 against 36.0 EUR, and 39.2 against 38.3 EUR for brand-new listings). The model trained on June is better by 3.0 EUR on all September listings, but by only 1.0 EUR on the 167 that were not in June (Wilcoxon p = 0.18). So the gain over the baseline measured on the September random split (8.4%) should not be assumed for new listings at another time.
- **The index follows only part of the shift** (for the median of the modelling listings, September to June is 1.26 against 1.23 for the index). The exploratory section below repeats the check with three snapshots and seven train and test pairs.

Data caveat for June: in the 20 June 2026 file the studios have a blank `bedrooms` (19.8% of the listings, and none of the values present is 0), so the studio flag is 0 for every June listing, and the model trained on June has no studio information. The validation schema for earlier snapshots tolerates this (`SNAPSHOT_SCHEMA` in `src/temporal.py`), and `models/temporal-validation-summary.json` records the blank shares.

Limits of this check: one earlier snapshot, three months apart, so time and season are confounded and nothing is known year on year. The December 2025 snapshot was not used: its price column is empty in every row. The frozen model keeps the September location scores. The hyperparameters came from a cross-validation on September data. The practical reading: the price level of a snapshot must be known (the market index above), or the data refreshed for each snapshot or season, and any output is valid for the snapshot level it was trained at.

## More data and a price-level adjustment (exploratory, not in the released model)

Three follow-up experiments ask whether more data or a different target would improve the model. They use the Madrid snapshots of 24 March, 20 June and 17 September 2026, with the same filters and features and the same LightGBM settings (nothing tuned). They are run by `python -m experiments.madrid_history` and `python -m experiments.level_shift`, read `data/raw` only and change nothing in `models/`. The released model is the one described above; the price-level adjustment of experiment 4 is part of the temporal check (`python -m src.temporal`, section above).

**1. Adding the earlier snapshots to the training data does not clearly help.** Same 242 September test listings as the headline; every test listing was removed from all training data, in every snapshot.

| Training data | MAE (EUR) | Gain over baseline | Range coverage |
|---|---|---|---|
| September only (released setup) | 33.2 (30.0 to 36.8) | 3.0 (8.4%) | 86% |
| + March and June, no snapshot feature | 33.2 (29.9 to 36.7) | 3.0 (8.3%) | 82% |
| + March and June, with the snapshot month as a feature | 32.7 (29.5 to 36.1) | 3.5 (9.8%) | 83% |

The 0.5 EUR difference is far inside the interval. The snapshots add 2,120 rows but only 404 listings that are not already in the September training set: most listings appear in every snapshot, so the effective sample grows much less than the row count.

**2. Extra location features do not help**, which supports leaving them out (see "Not used on purpose"). Repeated 5-fold cross-validation on the September training set: 19 current features 37.5 EUR; plus distances to the centre, the metro and the landmarks and the listing density 37.2 EUR; plus latitude and longitude 37.2 EUR. The fold-to-fold spread is about 1.8 EUR, so the 0.3 EUR difference is noise.

**3. The learning curve is still falling, slowly.** Test MAE against the number of training rows (10 random subsamples each): 193 rows 35.0 EUR; 386 rows 34.4; 580 rows 33.9; 773 rows 33.8; 967 rows 33.2. About 0.5 EUR per extra 190 rows, with no plateau yet. More distinct listings would help a little; more snapshots of the same listings add little.

**4. Modelling the price level removes the bias, but the model's edge over the baseline nearly disappears on new listings.** The temporal check above shows the price level moves by about 30 EUR between snapshots. Here the target is the price divided by a market index of the snapshot (the median quoted price of all small entire homes in the whole Madrid file: 135 EUR in March, 123 in June, 151 in September), and the prediction is rescaled by the index of the snapshot being predicted. The index needs no prices of the listings being predicted. The neighbourhood-median baseline is adjusted in the same way. Test listings are brand-new ones, absent from the training snapshots. **A** is the current approach (predict euros), **B** the level-adjusted one.

| Train on, test on | n | MAE A | MAE B | Mean error A, B | Coverage A, B | Gain of B over its baseline |
|---|---|---|---|---|---|---|
| June, Sep | 167 | 44.8 | 39.8 | +34, +3 | 67%, 81% | 1.2 (3.0%), p = 0.17 |
| March, Sep | 277 | 39.8 | 39.3 | +17, -1 | 70%, 74% | 0.6 (1.4%), p = 0.41 |
| March + June, Sep | 129 | 37.7 | 39.1 | +17, -3 | 78%, 81% | 0.4 (1.1%), p = 0.26 |
| March, June | 282 | 37.9 | 33.9 | -11, +3 | 67%, 74% | 0.4 (1.1%), p = 0.54 |
| September, June (backward) | 288 | 50.2 | 38.5 | -31, +2 | 56%, 67% | -0.1 (-0.1%), p = 0.67 |
| June, March (backward) | 154 | 39.0 | 39.9 | +14, +1 | 71%, 75% | 0.7 (1.8%), p = 0.23 |
| June + September, March (backward) | 116 | 36.4 | 39.3 | +9, -5 | 79%, 70% | 0.8 (2.0%), p = 0.27 |

What this shows:
- **The level adjustment removes the bias:** the mean error falls to within 5 EUR in all seven rows, from as much as +34 or -31 EUR.
- **It lowers the error when the price level moved a lot** (4 to 12 EUR in the June to September, March to June and September to June rows), and makes no clear difference, or is a little worse, when the shift was small or the training mixed several levels. Those differences are inside the confidence intervals.
- **Coverage rises in six of the seven rows** (67% to 81% in the best case) and falls in one (79% to 70%). It is still below the 80% target in four of the seven rows, so the range is not fixed.
- **Against a baseline that also knows the price level, the model's advantage is small and not statistically significant** (0.4 to 1.2 EUR, 1 to 3%, in the forward rows). The larger gain of the current approach over its baseline in the September rows (3 to 5 EUR) is partly because the baseline is hurt by the level shift too. The 8.4% gain on the random September split is the optimistic case; on brand-new listings from another snapshot the gain over a level-aware baseline is small.

Limits: three snapshots from one year, all in the central core; time and season are confounded. The index follows only part of the shift in the modelling segment's median (September to June: 1.23 for the index against 1.26 for the median; June to March: 0.91 against 0.88). Using it needs a fresh data download for each snapshot. The experiments are exploratory: their settings were chosen after seeing the temporal results, and they are not part of the release gate. The released model is not retrained on a relative target: with a single training snapshot, predicting price divided by the index and rescaling is the same as multiplying the model's price by the ratio of the indices, up to small differences for tree models (the temporal check's 40.1 EUR for the model trained on June against 39.8 EUR in experiment 4 for the same 167 listings). `models/app-metadata.json` records the index of the training snapshot (150.64 EUR for 17 September 2026), so a later snapshot can be handled with `data_processing.rescale`. The demo does not use it yet: it shows prices at the September 2026 level.

Data note: a fresh download of the 17 September 2026 listings file gives the same 1,209 modelling rows as the README, but about 11% of their `minimum_nights` values and one `bedrooms` value are blank. The validation schema first required at most 10% and no blanks, so `python -m src.data_processing` stopped on it; the thresholds are now at least 80% and 99% present. The schema thresholds had been set on an earlier download; whether Inside Airbnb re-issued the file was not checked. The experiments above do not call the schema check and impute the blanks, as the released pipeline does.

## Sensitivity to the segment (exploratory, not in the released model)

The model is built for central, active, well-rated, small entire apartments. That is a narrow slice, and a first-time host may be outside it. The rating threshold has a sensitivity check (notebook 03, section 8). `python -m experiments.segment_sensitivity` adds the other two choices: the distance from Puerta del Sol and the "small apartment" rule. For each variant the table is rebuilt with the same code, and LightGBM (with the hyperparameters of the released model, not re-tuned) is compared with the neighbourhood-median baseline by 5-fold cross-validation on the training part of a random 80/20 split. The test part is not used. Results are in `models/segment-sensitivity.csv`.

| Segment | Rows | Neighbourhoods | CV MAE model (EUR) | CV MAE baseline (EUR) | Gain (EUR, %) |
|---|---|---|---|---|---|
| **Released:** 1.3 km, up to 2 guests and 1 bedroom | 1,209 | 11 | 37.1 | 40.3 | 3.2 (8.0%) |
| Radius 2.0 km | 1,440 | 19 | 37.2 | 40.3 | 3.1 (7.8%) |
| Radius 3.0 km | 1,650 | 33 | 36.4 | 39.8 | 3.4 (8.6%) |
| All of Madrid (no radius) | 2,368 | 100 | 34.8 | 37.8 | 3.1 (8.1%) |
| Up to 4 guests and 2 bedrooms | 2,931 | 13 | 35.9 | 40.0 | 4.1 (10.2%) |
| No size limit (all entire homes) | 3,505 | 13 | 35.5 | 41.9 | 6.4 (15.3%) |
| Radius 3.0 km, up to 4 guests and 2 bedrooms | 4,027 | 37 | 36.0 | 40.5 | 4.6 (11.2%) |

What this shows:
- **The advantage over the baseline does not depend on the radius or the size rule.** It is about 3 EUR (8%) at every radius and grows to 4 to 6 EUR (10 to 15%) when larger apartments are allowed, where the neighbourhood median is a poorer guess because prices vary more. The paired Wilcoxon p-value is below 0.001 in every row (a rough check, since the folds share data).
- **The released segment is not an unusually easy one for the model.** Its gain is at the low end.
- **Absolute errors are not comparable across rows**: the price level and spread differ (the median training price goes from 152 to 185 EUR).

What it does not show: how the model behaves in a neighbourhood it has not seen in the wider areas (the spatial check covers the centre only), and whether the demo would be accurate there. The demo still refuses to answer outside the six covered neighbourhoods.

## An amenity index from PCA (exploratory, not in the released model)

The unsupervised part of the project (KMeans segments) is not used by the model. A more useful way to use unsupervised learning would be to compress the ten yes/no amenity columns into one to three components, so that the model has fewer parameters to learn from about 1,000 rows and a host can read a single "amenity index". `python -m experiments.amenity_index` tests this: the PCA is fitted on the training rows only, inside every cross-validation fold, and LightGBM keeps the released hyperparameters. The test set is not used. Results are in `models/amenity-index.csv`.

| Features | CV MAE (EUR), 5 seeds | Spread over seeds | Leave-one-neighbourhood-out MAE (EUR) | Variance explained |
|---|---|---|---|---|
| Ten amenity dummies (released) | 37.3 | 0.2 | 39.9 | |
| One component | 39.6 | 0.4 | 42.7 | 22% |
| Two components | 39.2 | 0.3 | 42.6 | 37% |
| Three components | 39.0 | 0.4 | 41.9 | 51% |

**It does not help, and it hurts.** Every version is 1.7 to 2.3 EUR worse in cross-validation (several times the seed-to-seed spread) and 2 to 3 EUR worse on unseen neighbourhoods. The reason is visible in the first component: it is a "comfort" axis (air conditioning, washer, TV, heating), while the amenities that carry the price signal (dishwasher, elevator) have small loadings. PCA keeps the variance of the amenities, not the part that explains the price, and fewer parameters did not make up for the lost signal. A supervised reduction (for example partial least squares, or a score fitted on price inside the folds) could behave differently; it was not tried. The released model keeps the dummies.

## Ethical considerations

- **Data:** public listing data only, no personal data in the model. Host names in the raw files are not used. Photos were not fetched (see `DATA_NOTICE.md`). The saved k-nearest-neighbours model (not the final model) stores a transformed, de-identified copy of the training rows, as every such model does; the other model files do not.
- **Fairness:** the model uses no demographic attributes, and we deliberately did not rate neighbourhoods by who lives there. We did not assess effects on different groups of hosts or guests, because no such attributes exist in the data.
- **Market effects:** if many hosts adopt the same suggested price, prices can converge. Treat the output as one reference among others.
- **Reliance:** a suggestion is not a guarantee. Showing the range and a plain "reasonable region, not an exact price" message is part of the design.

## Caveats and recommendations

- **Accuracy is modest.** The error is about 20% of a typical price, and the range is about 110 to 126 EUR wide.
- **Association, not cause.** A dishwasher or an elevator goes with higher prices, probably as a sign of a better building. Adding one does not necessarily raise your price.
- **Importance can be shared.** Permutation importance can understate or split the credit between correlated features, and shuffling one of two correlated features creates unrealistic rows (Molnar, *Interpretable Machine Learning*). Amenities that go together are such features, so read the ranking as indicative.
- **One snapshot, one city.** Prices change with season and events. Retrain on fresh data before relying on it later, and do not extend it to other areas without new data and a new evaluation.
- **Not stable over time.** Against the June 2026 snapshot the price level moved by about 30 EUR, the error rose to 42 to 50 EUR and the range covered 57 to 73% (see above). Retrain on fresh data for each snapshot or season. A year-on-year comparison has not been done.
- **Tested on unseen neighbourhoods only inside the centre.** Holding a neighbourhood out raises the error by about 2.4 EUR (see above); it has not been tested in outer districts or other cities.
- **Release gate and rollback.** `tests/test_artifacts.py` runs in CI before anything is published: the model files must match `models/SHA256SUMS`, the final model must beat the baseline, must have been chosen by cross-validation, and must agree with the demo on the feature columns. The demo checks the checksum before it loads a model. To roll back, check out an earlier commit of `models/`; the checksums change with the files.
- **No monitoring.** Nothing here tracks drift over time.
- **Run record.** A training run writes `models/run-metadata.json` (data fingerprint and snapshot, code revision, package versions, split, selection rule and test metrics), and CI runs the whole pipeline on synthetic data (`tests/test_pipeline_end_to_end.py`) to show it still works and repeats. The models committed here were trained before the record existed, so the file appears with the next `python -m src.training`.
- **Quoted prices.** The target is a quote for a stay of up to 14 nights; shorter and longer stays differ (about 165 EUR for up to 3 nights, 137 EUR for 8 to 14, 93 EUR for 28 or more in the raw data).

## How to use

```python
import joblib
import pandas as pd

model = joblib.load("models/final-model.pkl")  # needs lightgbm, scikit-learn and pandas (see app-streamlit/requirements.txt)
flats = {flag: 0 for flag in ["has_wifi", "has_kitchen", "has_air_conditioning", "has_heating", "has_washer",
                              "has_elevator", "has_tv", "has_workspace", "has_dishwasher", "has_self_check_in"]}
flats.update(has_wifi=1, has_kitchen=1, has_dishwasher=1)
row = pd.DataFrame([{
    "neighbourhood": "Embajadores", "location_score": 4.693, "property_type": "Entire rental unit",
    "accommodates": 2, "bedrooms": 1, "is_studio": 0, "beds": 1, "bathrooms": 1.0, "minimum_nights": 2, **flats,
}])
price = float(model.predict(row)[0])
print(f"suggested price: {price:.0f} EUR")
```

The location score of each covered neighbourhood is in `models/app-metadata.json`. The Streamlit app (`app-streamlit/app.py`) wraps the same model with the range and the scope check. For reuse in your own project (inputs, a Flask API example, limits, licence), see [docs/USING_THE_MODEL.md](docs/USING_THE_MODEL.md).
