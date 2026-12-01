# ML Test Score: self-assessment

A review of this repository against the rubric in *The ML Test Score: A Rubric for ML Production Readiness and
Technical Debt Reduction* (Breck, Cai, Nielsen, Salib, Sculley; Google). It was done by the author, not by an
independent reviewer, and it is a snapshot: re-check it when the code changes.

**Scoring rule (from the paper).** For each of the 28 tests, half a point if it was run manually and the result
documented, a full point if it runs automatically and repeatedly. Add up each of the four areas; the final score is
the **lowest** of the four.

## Result

| Area | Score (of 7) |
|---|---|
| Data | 5.5 |
| Model | 4.0 |
| ML infrastructure | 4.5 |
| Monitoring | 4.0 |
| **Final (the minimum)** | **4.0** |

**Read this score with care.** The rubric is written for systems that serve real traffic. This project is a
portfolio piece with a demo app, no online metrics, no users to canary and no served data. Four tests that depend
on that (marked *n/a* below) are scored 0 and the minimum still lands in the paper's "strong automated testing"
band. That band overstates how production-ready the project is; it reflects how much of the *offline* work is
automated. The honest summary is: strong tests and data checks for a research project, nothing for production
operation.

## Data tests

| # | Test | Score | Evidence |
|---|---|---|---|
| 1 | Feature expectations are captured in a schema | 1 | `src/validation.py` runs at the end of data processing, before training and for each snapshot in `src/temporal.py`; `tests/test_validation.py` |
| 2 | All features are beneficial | 0.5 | Permutation importance in notebook 03 and the model card. No ablation run |
| 3 | No feature's cost is too much | 0.5 | Decisions written in `src/training.py` (`amenities_count` and coordinates left out because a host cannot supply them) |
| 4 | Features adhere to meta-level requirements | 1 | `tests/test_feature_policy.py`: only the 19 documented features, none banned (reviews, host, price quotes, coordinates) |
| 5 | The data pipeline has appropriate privacy controls | 1 | No personal data as a feature (same test); `scripts/check_private.py` in CI keeps raw data and local books out of git; `DATA_NOTICE.md` |
| 6 | New features can be added quickly | 0.5 | One function (`engineer_features`), the schema, the policy test and the app row builder; documented here, not timed |
| 7 | All input feature code is tested | 1 | `tests/test_data_processing.py`, the end-to-end test |

## Model tests

| # | Test | Score | Evidence |
|---|---|---|---|
| 1 | Model specs are reviewed and submitted | 0.5 | In version control and merged through pull requests, but self-reviewed (one author) |
| 2 | Offline proxy metrics correlate with online impact | 0 | *n/a*: no online system or users |
| 3 | All hyperparameters have been tuned | 1 | `GridSearchCV`, 5 folds, for every model on each training run. The grids are small |
| 4 | The impact of model staleness is known | 0.5 | `src/temporal.py`: the price level moved about 30 EUR between two snapshots three months apart. Needs data, so not in CI |
| 5 | A simpler model is not better | 0.5 | Baselines and Ridge are compared. **The finding is unfavourable:** Ridge matches LightGBM on unseen neighbourhoods, and the neighbourhood median beats the frozen model on the June snapshot. LightGBM was kept by the pre-set rule (lowest cross-validated error) |
| 6 | Model quality is sufficient on important data slices | 1 | `disaggregated_metrics` runs on every evaluation (neighbourhood, apartment type, predicted price), with uncertainty. No pass/fail threshold per slice |
| 7 | The model is tested for considerations of inclusion | 0.5 | No demographic attributes; neighbourhoods were deliberately not rated by who lives there. Documented in the model card, not automated |

## ML infrastructure tests

| # | Test | Score | Evidence |
|---|---|---|---|
| 1 | Training is reproducible | 1 | `tests/test_pipeline_end_to_end.py`: a second run gives the same split, models and range |
| 2 | Model specs are unit tested | 1 | `tests/test_training.py` |
| 3 | The full ML pipeline is integration tested | 1 | The end-to-end test (raw snapshot to evaluation, on synthetic data) in CI |
| 4 | Model quality is validated before serving | 0.5 | `tests/test_artifacts.py` (release gate) runs in CI. It does not block the demo deploy, because branch protection is not enabled |
| 5 | The model is debuggable | 0.5 | Permutation importance and SHAP in notebook 03, the run record, models can be loaded and inspected |
| 6 | Models are canaried before serving | 0 | *n/a*: no serving infrastructure |
| 7 | Serving models can be rolled back | 0.5 | Models are in git and the rollback steps are in the model card. Never practised |

## Monitoring tests

| # | Test | Score | Evidence |
|---|---|---|---|
| 1 | Dependency changes result in notification | 1 | `.github/dependabot.yml` (weekly pull requests for Python packages and GitHub Actions), active once merged |
| 2 | Data invariants hold for training and serving inputs | 0.5 | Training: the schema. Serving: the demo's inputs are fixed widgets; no automated check of what is served |
| 3 | Training and serving features compute the same values | 1 | `tests/test_feature_policy.py` compares the app's row builder with the training features; the app checks the model's columns when it loads |
| 4 | Models are not too stale | 0.5 | Staleness is measured and documented; nothing alerts when a model gets old |
| 5 | The model is numerically stable | 1 | The end-to-end test and the release gate check that predictions are finite and in range |
| 6 | Computing performance has not regressed | 0 | *n/a*: not measured |
| 7 | Prediction quality has not regressed | 0 | *n/a*: no served data or labels. The release gate checks the stored results, which is not monitoring |

## What would raise the score, in order of value
1. Turn on branch protection so the release gate blocks a deploy (infrastructure 4).
2. Run the temporal and spatial checks on a schedule when new snapshots appear (model 4, monitoring 4).
3. Add a feature-ablation run and a per-slice quality threshold (data 2, model 6).
4. Validate and log the inputs the demo receives (monitoring 2).

The other tests need real users and traffic and do not apply to a project of this kind.
