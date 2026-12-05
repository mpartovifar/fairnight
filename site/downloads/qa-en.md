# Questions you may be asked, with short answers

**English** | [Español](qa-es.md) | [Deutsch](qa-de.md)

Study notes for the presentation. Every number comes from the project files (`models/`, `MODEL_CARD.md`, the notebooks). Say the answer in your own words; the bold part is the one sentence to remember.

## Numbers to know by heart

| What | Value |
|---|---|
| Listings in Madrid (raw) | 23,109 |
| Listings used | 1,209 (967 train, 242 test) |
| Features | 19 |
| Models compared | 6 supervised + baseline, plus KMeans |
| Final model | LightGBM |
| Test error (MAE) | 33.2 EUR (95% CI 30.0-36.8) |
| Baseline error | 36.2 EUR (95% CI 32.8-40.1) |
| Gain | 3.0 EUR, 8.4%, Wilcoxon p = 0.008 |
| R2 | about 0.13 |
| 80% range | 118 EUR wide on average (110 to 126 EUR, by predicted price); covers 85% of test listings |
| Demo | studio in Embajadores 148 EUR (95-213); with dishwasher and elevator 192 EUR (140-257) |

## About the problem and the data

**1. Why is this problem useful?**
**A new host has no market knowledge, and a wrong price costs either bookings (too high) or income (too low).** The tool gives a reference before publishing.

**2. Where does the data come from, and can you use it?**
Inside Airbnb, Madrid, snapshot dated 17 September 2026, licence CC BY 4.0. I credit the source and I do not republish the data, so `data/` is not in the repo and the README explains how to download it.

**3. Why only 1,209 of 23,109 listings?**
**I kept only the population the tool is for:** entire homes for up to 2 guests and at most 1 bedroom, active (a review in the last year), rated 4 stars or more, within 1.3 km of Puerta del Sol, with a valid price quote of up to 14 nights.

**4. Is filtering on rating and activity a bias?**
Yes, and it is deliberate: **I want the tool to learn from prices that work, not from empty or neglected listings.** The limit is that it says what well-rated active listings charge, not what a poor listing could charge. Reviews select the rows; they are never model features.

**5. Why did you cap price quotes at 14 nights?**
A price is a quote for a particular stay. Longer stays often carry a discount, so I kept quotes of up to 14 nights. The quoted price is not the price actually paid; that is a stated limitation.

**6. Did you check for data leakage?**
Yes. **Reviews, host history and the price-quote columns are excluded.** Imputation, scaling and encoding happen inside each cross-validation fold, and the test set was used once, at the end.

## About the method

**7. Why regression, and why MAE?**
The goal is a price in euros, so regression. **MAE is in euros per night, which a host understands directly.** RMSE and R2 are reported as secondary metrics.

**8. Which models did you try, and why those?**
Ridge and KNN (simple, linear and distance-based), Random Forest and Gradient Boosting (trees), XGBoost and LightGBM (modern boosting), plus a baseline (neighbourhood median). Six supervised models, more than the minimum of five. All use a Pipeline and a GridSearchCV with 5 folds.

**9. Why LightGBM, if XGBoost scored better on the test set?**
**I chose LightGBM by cross-validation before opening the test set.** Picking the test winner afterwards would be cherry-picking. The six models are not clearly different (CV intervals overlap), so the choice makes little practical difference.

**10. How do you know you are not overfitting?**
Cross-validation inside a Pipeline, hyperparameter search only on the training data, and a test set (242 listings) used once. The test error (33.2) is in the same range as the CV error (37.1; only 242 test listings, so that estimate is noisy), and the model beats the baseline in both.

**11. What did KMeans add?**
It is the unsupervised part. **k = 2 with a silhouette of 0.19, which means weak segments.** I report it honestly: the market does not split into clear groups.

**12. Did you try deep learning?**
No. With about 970 rows and tabular features, linear and tree-based models are the standard choice, and a neural network would not be expected to help.

## About the results

**13. The gain is only 3 EUR. Is it worth it?**
The gain is modest. **The model gives a market reference and a typical range; it does not give accuracy to the euro.** The ROI figure is only an illustration (10 EUR of mispricing on about 180 nights is about 1,800 EUR a year); I did not measure how wrong first-time hosts' own guesses are.

**14. Is the 3 EUR gain real or just noise?**
**A paired Wilcoxon test gives p = 0.008.** The two 95% intervals overlap, but the paired test compares the two models on the same listings, which is the right comparison.

**15. Why is R2 only 0.13?**
Much of the price depends on things the tool cannot see: photos, finishes, the exact street and the host's service. The signal in the data is weak (all correlations with price are below 0.25), so I judge the model against a baseline, not against a perfect score.

**16. What does the price range mean?**
It is the 10th to 90th percentile of out-of-fold errors on the training data, scaled by a line that grows with the predicted price. **It aims at 8 in 10 listings and covered 85% of the test listings (95% interval 80 to 89%).** The width follows the predicted price, from about 110 EUR in the lowest third to 126 EUR in the highest, but only a little, because the error grows only weakly with the price. It is a reasonable region, not an exact price.

**17. Where does the model do worse?**
It overestimates cheap listings and underestimates expensive ones (Spearman 0.85 between the error and the actual price), a typical effect when the signal is weak. The error is larger for the top third of predicted prices (37.3 against 31.2 EUR). Range coverage is also lower there (83% against 88%), but the 95% intervals overlap (73 to 89% and 79 to 93%), so that difference is not established. By group, studios are over-predicted by about 11 EUR on average.

**18. Do a dishwasher and an elevator raise the price?**
**No, that is an association, not a cause.** They are probably signals of a better or renovated building. Adding one will not necessarily raise your price, and the demo says so.

**19. Does the result hold if you change the selection?**
**The conclusion holds, but the best model changes.** With a stricter filter (rating 4.5 or higher, 1,032 listings) every model still beats the baseline on cross-validation (39.9 EUR), but the best model becomes the random forest (35.9 EUR), another sign that the models are not clearly different. On that table's test set, KNN is level with the baseline (36.4 against 36.3 EUR).

## About the demo, scope and ethics

**20. Why does the demo refuse to price "Somewhere else in Madrid"?**
**Because the tool only gives a price where it has evidence.** It covers six central neighbourhoods; outside them it would be guessing.

**21. Why not use coordinates, reviews or photos?**
A new host has no reviews, and the demo only knows the neighbourhood, not the exact address. Photos are not used because I did not fetch them: they belong to the hosts and Airbnb's terms do not allow automated access. Photos are a possible next step, only with permission. Replacing exact coordinates, distances and density with neighbourhood-level location raised the random forest's cross-validation error by only about 0.3 EUR (36.07 to 36.38; noise about 2.2 EUR).

**22. Is there an ethical or fairness risk?**
I decided not to rate neighbourhoods by who lives there: that would be profiling by origin and is not a valid measure of safety or quality. The model uses only listing characteristics, no personal data. The model card lists out-of-scope uses, such as automatic pricing without a person checking.

**23. Can this be deployed?**
It runs as a Streamlit app on a laptop with no licence cost. Online hosting is possible but I have not tested it. In production, I would refresh the data every quarter so prices follow the market.

## About the future

**24. What would you do with more time?**
Extend to other cities and outer districts, refresh the data every quarter, add quality signals (finishes, listing text; photos with permission), predict occupancy as well as price, and make the range adapt to the price level. Also measure how far first-time hosts' own guesses are off, to quantify the real benefit.

**25. What is the biggest limitation?**
**Modest accuracy from a small, single-snapshot dataset of quoted prices, for central Madrid only.** It is a reference for a new host, not a guarantee.

## About generalisation

**26. Does the model work in a neighbourhood it has not seen?**
**Partly.** I held out one neighbourhood at a time and predicted it with a model trained on the others. The error rose by about 2.4 EUR compared with a random split (39.2 against 36.7 EUR), so part of the model's skill is specific to the neighbourhoods it has seen. It still beat a baseline that ignores location, by 1.1 EUR (95% interval 0.2 to 2.3 EUR, resampling neighbourhoods), and Ridge did about as well as LightGBM there. All six neighbourhoods are in the city centre, so this says nothing about outer districts or other cities.

**27. Does the model hold up over time?**
**Not across snapshots.** I tested it on an earlier snapshot (June 2026). The price level moved by about 30 EUR in three months, so a model fitted on one snapshot was off by roughly that much on the other: the error was 42 to 50 EUR, against 32 to 37 EUR inside a snapshot. It kept some ranking skill, but had no consistent advantage over the neighbourhood median across time, and the typical range covered 57 to 73% instead of 80%. The data has to be refreshed for each snapshot or season. Rescaling the prices by a market index of each snapshot (the median quoted price of all small entire homes in the file) removes most of the level shift: the mean error falls to within 3 EUR and the error to 36 to 40 EUR. But then the model is no better than the neighbourhood median on the June listings, and only 1.0 EUR better on new September listings (not significant). Only one earlier snapshot was usable (the December 2025 file has no prices), so a year-on-year comparison has not been done.

**28. Would more data, or modelling the price level, make the model better?**
**Only a little.** I tested it. Adding the earlier snapshots (March and June) to the training data did not clearly help (32.7 to 33.2 EUR against 33.2 EUR), because most listings appear in every snapshot, so there are few new flats. Distance and density features did not help either. The learning curve is still falling slowly, so more distinct listings would help a little. Modelling the price level (predicting the price relative to a market index of the snapshot) removed the bias between snapshots: the mean error fell from as much as 34 EUR to within 5 EUR, and the range covered more listings in six of seven cases. But against a baseline that also knows the price level, the model's advantage on brand-new listings is only 0.4 to 1.2 EUR (1 to 3%) and not statistically significant. These are exploratory results; the released model is unchanged.
