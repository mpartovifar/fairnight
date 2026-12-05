# Licence for documents

Unless stated otherwise, the written and visual material in this repository is licensed under the **Creative Commons Attribution 4.0 International licence (CC BY 4.0)**: <https://creativecommons.org/licenses/by/4.0/>

This covers the READMEs, the reports and decks in `docs/`, the figures, and the text of the notebooks.

You may share and adapt this material, including commercially, if you give appropriate credit (Michael Arman Partovifar, with a link to this repository), link to the licence, and indicate if you made changes.

## Repository architecture, workflow and configuration

The way this repository is designed is also material under CC BY 4.0. That means the written description of the architecture (folder layout, how `src/`, `tests/`, `models/`, `notebooks/`, `docs/`, `scripts/` and `app-streamlit/` fit together), the development workflow (`Makefile` targets, CI, pull-request and release flow, labels, issue and PR templates, `CONTRIBUTING.md`) and the configuration conventions that shape the structure and code (`ruff.toml`, `pytest.ini`, requirements files, `.github/`).

If you build your own project on this architecture, workflow or configuration, or adapt it as a template, you must:

1. **Credit** Michael Arman Partovifar and link to <https://github.com/mpartovifar/fairnight>, for example in your README or `CITATION.cff`.
2. **Link** to the CC BY 4.0 licence.
3. **Say what you changed.**

The configuration and workflow files themselves (`Makefile`, `ruff.toml`, `pytest.ini`, `.github/workflows/`) are text files, and the MIT licence in `LICENSE` already requires you to keep the copyright notice when you copy them. The credit rule above applies on top of that to the design as a whole.

## What this licence does not cover

- **Code:** MIT licence, see `LICENSE`. Where a file is both code and part of the architecture, workflow or configuration above, both apply: keep the MIT notice and give the credit described above.
- **Data:** not part of this repository. The Inside Airbnb and OpenStreetMap data keep their own licences, see `DATA_NOTICE.md`.
- **Third-party material:** the Font Awesome icons in the decks (CC BY 4.0) keep their own terms, see `DATA_NOTICE.md`.
