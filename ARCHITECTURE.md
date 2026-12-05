# Architecture

How this repository is built and why. The design is documented here so that it can be understood, reused and credited: see [Reuse and credit](#reuse-and-credit). The day-to-day process is in [WORKFLOW.md](WORKFLOW.md).

## Design principles

1. **Raw data in, checked artefacts out.** Nothing is trained on data that has not passed a written schema.
2. **No leakage by construction.** Only what a new host knows is a feature. Preprocessing sits inside the cross-validation folds. The test set is used once, after the model is chosen.
3. **Claims are gated by tests.** If the final model stops beating the baseline, or a model file changes without its checksum, the build fails.
4. **Report limits next to results.** Every generalisation check (new neighbourhood, new time) has its own module, its own output files and a line in the model card.
5. **One command per step.** Every stage is a `make` target, and CI runs the same targets.

## Data flow

```
data/raw  ──►  src/data_processing  ──►  data/processed
 (not in git)        │ validation.py (schema check)
                     ▼
              src/training  ──►  data/train, data/test
                     │            models/*.pkl, SHA256SUMS, cv-results.csv
                     ▼
              src/evaluation  ──►  models/test-results.csv, test-by-group.csv
                     │
        ┌────────────┼─────────────┐
   src/spatial   src/temporal   experiments/
   (unseen        (another        (level shift,
   neighbourhood) snapshot)       history; optional)
                     │
                     ▼
        app-streamlit/  ·  examples/ (Flask, FastAPI)  ·  site/ (EN, ES, DE)
```

## Folder map

| Path | Role |
|---|---|
| `src/` | The library. One module per concern: `data_processing`, `validation`, `training`, `evaluation`, `baseline`, `spatial`, `temporal`, `artifacts`, `runinfo` |
| `models/` | Trained models, cross-validation and test results, validation summaries, `SHA256SUMS` |
| `data/` | `raw`, `processed`, `train`, `test`. Contents are not tracked (the source data may not be republished) |
| `tests/` | Unit, policy and end-to-end tests, including the release gates |
| `app-streamlit/` | The demo, with its own `requirements.txt` |
| `examples/` | `flask-api` and `fastapi-api` (with Dockerfile and `monitor.py`) showing how to use the model |
| `experiments/` | Optional studies that do not change the released model |
| `notebooks/` | Data sources, cleaning and EDA, training and evaluation |
| `docs/` | Report, Q&A, presentations (EN, ES, DE), deployment and model-use guides, ML Test Score review |
| `site/` | One-page project site, built by `site/build.py`, published by GitHub Pages |
| `scripts/` | Repository tooling: `check_private.py`, `make_changelog.py` |
| `.github/` | Workflows, issue and PR templates, labels, CODEOWNERS, Dependabot |

Top-level governance files: `MODEL_CARD.md`, `DATA_NOTICE.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `CITATION.cff`, `LICENSE`, `LICENSE-DOCS.md`.

## Guards (what makes the design trustworthy)

| Guard | Where | What it stops |
|---|---|---|
| Schema validation | `src/validation.py` | A changed or broken source file silently training a model |
| Feature policy tests | `tests/test_feature_policy.py` | A banned feature (reviews, coordinates) reaching the model; app and model columns drifting apart |
| Model integrity | `src/artifacts.py`, `models/SHA256SUMS` | A tampered or edited pickle being loaded |
| Release gates | `tests/test_artifacts.py` | Final model no longer beating the baseline, not being the best by cross-validation, or range coverage leaving its target |
| Run record | `src/runinfo.py` | "It worked on my machine": stores data fingerprint, code revision, package versions, split and selection rule |
| Reproducibility test | `tests/test_pipeline_end_to_end.py` | A second run giving a different split, models or range |
| Privacy check | `scripts/check_private.py` | Machine paths or private folders reaching git |
| Docs tests | `tests/test_docs.py`, `tests/test_site_build.py` | Documentation and site drifting from the code |

## Configuration that shapes the structure

| File | Decision it encodes |
|---|---|
| `requirements.txt`, `requirements-dev.txt` | Pinned runtime and dev dependencies |
| `ruff.toml` | 120-column lines, rule set `E, F, B, C4, RUF`, notebooks excluded |
| `pytest.ini` | Tests in `tests/`, repo root on the path, quiet output |
| `Makefile` | The public command set; CI mirrors `make check` |
| `.github/workflows/` | CI, Docker build and smoke test, Pages, PR labelling, label sync |
| `CITATION.cff` | How to cite the work |

## Reuse and credit

The written architecture, workflow and configuration conventions are licensed under CC BY 4.0 (see [LICENSE-DOCS.md](LICENSE-DOCS.md)). If you base your own project on this design, credit Michael Arman Partovifar, link to <https://github.com/mpartovifar/fairnight>, and say what you changed. Code files stay under MIT, see [LICENSE](LICENSE).
