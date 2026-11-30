# Model card: Madrid Airbnb price helper

Format after *Model Cards for Model Reporting* (Mitchell et al., 2019). Numbers come from the executed notebook `notebooks/03-training-evaluation.ipynb` and from `models/test-results.csv` and `models/test-by-group.csv`, which `python -m src.evaluation` regenerates.

## Model details

- **What it is:** a regression model that suggests a nightly price, and a typical range, for a small apartment in central Madrid.
- **Version and date:** 1.0, 29 November 2026.
- **Developer:** Michael Arman Partovifar (individual project).
- **Model type:** a scikit-learn `Pipeline` (median imputation, one-hot encoding, then a LightGBM regressor with 200 trees, learning rate 0.03, 15 leaves and at least 20 samples per leaf). Chosen by 5-fold cross-validated MAE from six model families (Ridge, KNN, Random Forest, Gradient Boosting, XGBoost, LightGBM); the six are statistically tied.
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
- **Range:** the 10th to 90th percentile of out-of-fold residuals on the training data (-52.6 to +65.1 EUR), meant to cover about 8 in 10 listings.

## Evaluation data

242 listings (20% of 1,209), chosen at random with seed 42 and not used for training, tuning or model choice. Same population as the training data: central, active (a review in the last year), rated 4 stars or more, and a price quote for a stay of up to 14 nights.

## Training data

967 listings from Inside Airbnb (Madrid, collected 17 September 2026), filtered to entire homes for up to 2 guests with at most 1 bedroom, price 20 to 300 EUR, active, rated at least 4.0, within 1.3 km of Puerta del Sol. The full funnel (23,109 to 1,209 listings) is in `notebooks/02-cleaning-eda.ipynb`. The price is a quoted price for a particular stay, not a price actually paid.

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
| Universidad | 49 | 36.4 | +4.9 | 84% |
| Cortes | 31 | 38.5 | -7.3 | 77% |
| Palacio | 31 | 27.3 | +1.6 | 90% |
| Justicia | 27 | 33.9 | -0.2 | 85% |
| Sol | 26 | 26.2 | -5.6 | 92% |
| One bedroom | 189 | 33.5 | +4.7 | 85% |
| Studio | 53 | 32.3 | -11.4 | 85% |
| Predicted price: low third | 81 | 31.2 | +4.9 | 89% |
| Predicted price: middle third | 80 | 31.0 | +5.5 | 85% |
| Predicted price: high third | 81 | 37.3 | -6.8 | 80% |

*Bias is the mean of (actual minus predicted): a negative number means the model **over**-predicts.*

What this shows:
- **Studios are over-predicted by about 11 EUR on average.**
- **Errors are larger, and the range is less reliable, for expensive listings** (coverage 80% against 89% for cheap ones). The residuals correlate with the actual price (Spearman 0.85): the model overestimates cheap listings and underestimates expensive ones.
- Cortes has the largest error and the lowest range coverage.
- Each group has few listings, so differences between neighbourhoods are suggestive, not established.

## Ethical considerations

- **Data:** public listing data only, no personal data in the model. Host names in the raw files are not used. Photos were not fetched (see `DATA_NOTICE.md`). The saved k-nearest-neighbours model (not the final model) stores a transformed, de-identified copy of the training rows, as every such model does; the other model files do not.
- **Fairness:** the model uses no demographic attributes, and we deliberately did not rate neighbourhoods by who lives there. We did not assess effects on different groups of hosts or guests, because no such attributes exist in the data.
- **Market effects:** if many hosts adopt the same suggested price, prices can converge. Treat the output as one reference among others.
- **Reliance:** a suggestion is not a guarantee. Showing the range and a plain "reasonable region, not an exact price" message is part of the design.

## Caveats and recommendations

- **Accuracy is modest.** The error is about 20% of a typical price, and the range is about 118 EUR wide.
- **Association, not cause.** A dishwasher or an elevator goes with higher prices, probably as a sign of a better building. Adding one does not necessarily raise your price.
- **One snapshot, one city.** Prices change with season and events. Retrain on fresh data before relying on it later, and do not extend it to other areas without new data and a new evaluation.
- **No monitoring.** Nothing here tracks drift over time.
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

The location score of each covered neighbourhood is in `models/app-metadata.json`. The Streamlit app (`app-streamlit/app.py`) wraps the same model with the range and the scope check.
