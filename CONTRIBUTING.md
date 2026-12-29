# Contributing to ModelGuardAI

Thank you for helping improve open-source AI model lifecycle monitoring.

## Getting started

1. Fork the repository and create a focused branch from `main`.
2. Read [README.md](README.md), [PUBLIC_MONITOR.md](PUBLIC_MONITOR.md) and [ROADMAP.md](ROADMAP.md).
3. Use Python 3.10+ for development (the original CLI supports Python 3.9+). For dashboard work use Node.js 20.9+ and install requirements below.
4. Make focused changes and add regression tests. Avoid unrelated formatting or dependency changes.
5. Open a pull request describing the problem, implementation, test results and remaining limitations.

## Tests

Run from the repository root:

```bash
python -m unittest discover -s tests -v
```

For dashboard changes, install `requirements-dashboard.txt`, then run:

```bash
python -m pip install -r requirements-dashboard.txt
python -m unittest discover -s tests -v
npm --prefix frontend ci
npm --prefix frontend run build
python -m scripts.smoke_dashboard
```

Use mocked network responses and synthetic model evidence for unit tests. Do not require paid provider calls or real credentials in automated tests. Test changes from a clean checkout when possible, and retain the existing Windows/Linux/macOS checks.

## Evidence and safety

- Distinguish a public model mention, an authenticated catalogue listing, and successful inference.
- Cite official provider documentation and record date, exact model scope, and limitations when changing lifecycle extraction.
- Do not classify a model as retired simply because it is missing or a source is inaccessible.
- Keep network requests bounded and respect the existing provider allowlists and robots checks.
- Never commit keys, confidential registries, production databases, or sensitive logs.
- Report security concerns privately as described in [SECURITY.md](SECURITY.md).

Changes should be reviewed by a maintainer before merging. Do not bypass failing tests to ship a change. Contributions are under the project's [MIT licence](LICENSE).
