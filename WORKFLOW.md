# Workflow

How work moves from an idea to a merged, released change. The structure it runs on is in [ARCHITECTURE.md](ARCHITECTURE.md).

## Local loop

```bash
make dev        # pinned requirements plus test and lint tools
make data       # raw -> processed (schema checked)
make train      # models, split, checksums, run record
make evaluate   # score on the held-out test set (used once)
make check      # lint + security + privacy + tests: exactly what CI runs
```

Run `make help` for every target. If `make check` passes locally, CI should pass.

## Method rules (from the project's design)

1. Decide features before modelling; keep anything a new host would not know out of the model.
2. Fit all preprocessing inside the cross-validation folds.
3. Choose the final model by cross-validation, then touch the test set once.
4. Compare against a naive baseline and a paired test; report the interval, not only the point value.
5. Add a generalisation check (new neighbourhood, new time) before claiming the model "works".
6. Write what did not help (more data, more features) next to what did.

## Change flow

1. **Branch** from `main`.
2. **Commit** with Conventional Commit messages (`feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`). They feed the changelog.
3. **Open a pull request** with a Conventional Commit title. The PR template asks what changed and how it was checked.
4. **Automation** (`pr-automation.yml`) labels the PR from the changed files (`labeler.yml`) and from the title prefix, and assigns it. It never runs code from the PR.
5. **CI** (`ci.yml`) runs lint, bandit, the privacy check and the tests with coverage, then builds the FastAPI image and smoke-tests the container.
6. **Merge.** `pr-merged.yml` re-applies labels on the final title. A push that touches `site/`, `docs/`, the model card or the READMEs triggers `pages.yml`, which republishes the site.
7. **Changelog:** `make changelog` regenerates `CHANGELOG.md` from the commit subjects.

## Updating the model

1. Download the new snapshot into `data/raw/` (not tracked; see [DATA_NOTICE.md](DATA_NOTICE.md)).
2. `make data`, then `make train`, then `make evaluate`.
3. Run `python -m src.spatial` and `python -m src.temporal` and read the new numbers.
4. Commit the new `models/` files together with `SHA256SUMS`. The release-gate tests must pass.
5. Update the model card and the README results in the same pull request.

## Repository automation

| Item | Source of truth |
|---|---|
| Labels | `.github/labels.yml`, synced by `labels.yml` on push to `main` |
| Area labels | `.github/labeler.yml` |
| Dependency updates | `.github/dependabot.yml` |
| Reviewers | `.github/CODEOWNERS` |
| Actions | Pinned to commit hashes, with the version in a comment |

## Reuse and credit

This workflow and its configuration are covered by the CC BY 4.0 clause in [LICENSE-DOCS.md](LICENSE-DOCS.md). If you adapt them, credit Michael Arman Partovifar, link to <https://github.com/mpartovifar/fairnight>, and say what you changed.
