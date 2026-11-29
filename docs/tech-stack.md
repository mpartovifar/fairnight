# Tech stack

The tools and libraries used in this project, as built. Exact versions are pinned in `requirements.txt`, `requirements-dev.txt` and `app-streamlit/requirements.txt` (Python 3.12).

- **Data:** pandas, numpy; Inside Airbnb Madrid (listings, reviews, neighbourhoods) and OpenStreetMap metro stations via the Overpass API.
- **EDA and statistics:** matplotlib, seaborn, scipy (Kruskal-Wallis, Mann-Whitney, Wilcoxon, Spearman, bootstrap), statsmodels (Holm correction).
- **Modeling:** scikit-learn `Pipeline` + `ColumnTransformer` + `GridSearchCV` (5-fold, MAE); Ridge, KNN, Random Forest, Gradient Boosting, XGBoost, LightGBM; KMeans + PCA. Final model: LightGBM.
- **Interpretation:** permutation importance and SHAP.
- **Persistence:** joblib pickles in `models/`.
- **Demo:** Streamlit with an English / Spanish / German selector.
- **Model documentation:** `MODEL_CARD.md` (model card format) with results by group from `models/test-by-group.csv`.
- **Testing and checks:** pytest, pytest-cov, ruff, bandit, GitHub Actions.
- **Decks:** pptxgenjs.
- **Not used:** imbalanced-learn (no class imbalance), TensorFlow, Optuna, SQLAlchemy.
