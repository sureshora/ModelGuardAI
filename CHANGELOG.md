# Changelog

## Unreleased

- Explicitly close temporary SQLite test database connections for Windows compatibility while preserving transaction commits.
- Refresh the roadmap to distinguish v2.2 features from proposed enhancements.

## 2.2.0 — GitHub run-mode integration

- Codespaces dev container, dependency setup and private port 8080 preview.
- Manual and daily GitHub Actions public lifecycle scans, with verified SQLite,
  JSON and CSV artifacts and retained history restoration.
- Explicit partial-evidence workflow summaries and safe failure handling.
- Codespaces previews are read-only; dashboard Settings links to GitHub Actions.
- Dashboard CI builds the production frontend and runs the same-origin smoke test.
- New run-mode guide and offline verification tests.

## 2.2.0 — local web dashboard

- Next.js static production export, served by FastAPI alongside the read-only SQLite API.
- Search/filter/paginate models, evidence/history, provider health, dates, replacements, browser-local watchlist, filtered CSV/JSON downloads.
- Optional local single-worker scan, off by default; no AI keys.
- Seven additional API tests; existing CLI, lifecycle parsers and MIT license unchanged.
- Provider extractor limitations remain unchanged; no email alerts, automatic migration or built-in scheduling.


## 2.0.0 — public lifecycle monitoring

- 21 public provider profiles, structured discovery, lifecycle evidence and SQLite model master.
- Exact model/version scope, explicit deprecation/retirement, redirected alias handling and conflict detection.
- Safe bounded per-provider redirects and robots checks; public validation surfaces failures.
- Preserves authenticated and legacy public CLI and MIT license.
- Offline tests and dated live source validation report.


## 1.0.0 — initial preview

- Seven provider catalogue adapters.
- JSON model registry and timestamped reports.
- CLI and offline unit tests.
- MIT license and user documentation.
- Automated CI configuration.

Live provider compatibility has not been independently verified. Retirement tracking and automated migration are future features.
