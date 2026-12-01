# Security Policy

## Supported versions

This is a single-branch project. Security fixes are applied to the latest
commit on `main`; older commits and forks are not patched.

| Version | Supported |
| ------- | --------- |
| `main` (latest) | Yes |
| Anything else | No |

## Reporting a vulnerability

**Please do not open a public issue for security problems.**

Report privately by either:

1. Using GitHub's [private vulnerability reporting](https://github.com/mpartovifar/fairnight/security/advisories/new)
   ("Security" tab, then "Report a vulnerability"), or
2. Emailing <michael.arman.p94@gmail.com> with the subject line `[fairnight security]`.

Please include:

- A description of the issue and its potential impact
- Steps to reproduce, or a proof of concept
- The affected file, commit, or dependency and version
- Any suggested fix

## What to expect

- **Acknowledgement** within 5 working days.
- **Assessment and plan** within 14 days, including whether the report is
  accepted and the expected timeline.
- **Fix and disclosure**: accepted issues are fixed on `main` and credited in
  the release notes or CHANGELOG unless you prefer to stay anonymous. Please
  allow a reasonable period before public disclosure.

This is a volunteer-maintained project, so these are good-faith targets, not
guarantees.

## Scope

In scope: the code in this repository (`src/`, `app-streamlit/`, `scripts/`),
the CI workflows, and pinned dependencies.

Out of scope: vulnerabilities in third-party services (Streamlit Community
Cloud, GitHub, Inside Airbnb) that should be reported to those vendors, and
issues that need physical access or an already-compromised machine.

## Data and privacy

The project uses public Inside Airbnb data (see [DATA_NOTICE.md](DATA_NOTICE.md)).
If you find personal data, secrets, or machine-specific paths committed to the
repository, report it the same way. `make privacy` runs a check for these.

## Automated checks

CI runs `bandit` and Dependabot monitors dependencies and GitHub Actions.
