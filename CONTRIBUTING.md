# Contributing

Thanks for your interest in improving the Madrid Airbnb Price Helper. Bug
reports, fixes, documentation, translations, and ideas are all welcome.

By participating you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
Report security problems privately, as described in [SECURITY.md](SECURITY.md).

## Ways to contribute

- **Report a bug** or **suggest a feature** using the
  [issue templates](https://github.com/mpartovifar/fairnight/issues/new/choose).
- **Improve documentation** or the EN/ES/DE translations (README, app, site).
- **Fix a bug or add a feature** through a pull request.

For larger changes, please open an issue first so we can agree on the approach
before you invest time.

## Development setup

Requires Python 3.12.

```bash
git clone https://github.com/mpartovifar/fairnight.git
cd fairnight
python3 -m venv .venv && source .venv/bin/activate
make dev          # pinned requirements plus test and lint tools
```

Useful targets (`make help` lists all):

| Command | What it does |
|---|---|
| `make data` | Process `data/raw` into `data/processed` |
| `make train` | Train the models |
| `make evaluate` | Score the models on the held-out test set |
| `make app` | Run the Streamlit demo |
| `make lint` | Run ruff |
| `make test` | Run pytest with coverage |
| `make security` | Run bandit |
| `make privacy` | Check that no private paths or folders are tracked |
| `make check` | Everything CI runs |

## Workflow

1. Fork the repository and create a branch from `main`
   (for example `fix/price-range-bug` or `feat/new-metric`).
2. Make focused changes, with tests for new behavior.
3. Run `make check` and make sure it passes.
4. Commit using [Conventional Commits](https://www.conventionalcommits.org/)
   (`feat:`, `fix:`, `docs:`, `test:`, `chore:`, `refactor:`). The
   CHANGELOG is generated from commit messages with `make changelog`.
5. Open a pull request against `main` and fill in the template.

## Pull request titles, labels and automation

Pull request titles must follow [Conventional Commits](https://www.conventionalcommits.org/):
`type(optional-scope): short description`, for example `feat(app): add German labels`.
The CHANGELOG is generated from these titles, and the PR automation checks them.

| Title type | Label added |
|---|---|
| `feat` | `enhancement` |
| `fix` | `bug` |
| `docs` | `documentation` |
| `test` | `tests` |
| `ci` | `ci` |
| `build`, `chore`, `revert` | `maintenance` |
| `refactor`, `style` | `refactor` |
| `perf` | `performance` |

What happens automatically (see `.github/workflows/`):

- **Opened or edited PR** (`pr-automation.yml`): labels are added from the files you
  changed (`.github/labeler.yml`: `documentation`, `code`, `tests`, `ci`, `app`, `data`,
  `model`, `dependencies`, `community`) and from the title type above. The author is
  assigned. A non-conventional title fails the check.
- **Scopes**: `feat(<scope>)` adds the label `scope: <scope>`. An existing label is reused.
  A new one is created only for maintainers and collaborators; for other contributors an
  unknown scope is skipped, and a maintainer can add it to `.github/labels.yml`.
- **Dependabot** titles use `chore(deps): ...` (set in `.github/dependabot.yml`).
- **After merge** (`pr-merged.yml`): the labelling runs once more on the final title, so
  merged PRs keep accurate labels.
- **Label definitions** live in `.github/labels.yml`. To add or change a label, edit that
  file; `labels.yml` syncs it to GitHub when the change reaches `main`.
- Linked issues are not automatic: write `Closes #123` in the PR description.
- Labels are only added, never removed. If you change a title type, remove the old label by hand.

## Standards

- **Style**: ruff is the linter (`ruff.toml`). Keep functions small and typed
  where practical.
- **Tests**: pytest, in `tests/`. Bug fixes should include a regression test.
- **Dependencies**: requirements are pinned. Explain any new or upgraded
  dependency in the pull request.
- **Docs**: update the README, [MODEL_CARD.md](MODEL_CARD.md), and translations
  when behavior, results, or limitations change.

## Data and model changes

- Do not commit raw data you are not licensed to redistribute. See
  [DATA_NOTICE.md](DATA_NOTICE.md).
- Do not commit personal data, secrets, or absolute machine paths
  (`make privacy` checks this).
- If a change alters the metrics, features, or known limitations, update the
  model card and report the held-out test result honestly. The test set is for
  a single final evaluation, not for tuning.

## Licensing

Contributions are licensed under the repository's licenses: MIT for code
([LICENSE](LICENSE)) and the documentation licence in
[LICENSE-DOCS.md](LICENSE-DOCS.md). By submitting a pull request you confirm you
have the right to contribute the work under these terms.

## Questions

Open a GitHub issue or discussion, or contact the maintainer at
<michael.arman.p94@gmail.com>.
