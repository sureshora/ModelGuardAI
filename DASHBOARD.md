# ModelGuardAI — Dashboard v2.2

The web dashboard reads your existing `public_models.db`. It does not create fake model records or contact AI inference APIs. Its status counts represent **last documented master states**, not real-time account availability. Source errors and latest observation history are shown separately.

## GitHub Codespaces and Actions

See [GitHub run-mode guide](GITHUB_RUN_MODE.md) for the private forwarded
dashboard and scheduled or manual public lifecycle monitoring. The Actions
database is a downloadable artifact; the Codespaces dashboard reads its own
local database. Restore the artifact or run the CLI before viewing live results.
Forwarded dashboards deliberately cannot start scans from the browser.

## Windows installation

Requires Python 3.10+ for the dashboard, Node.js 20.9+ and npm. The original Python CLI remains standard-library-only.

```powershell
cd C:\business\26-projects\ModelGuardAI
git pull origin main
py -m pip install -r requirements-dashboard.txt
cd frontend
npm ci
npm run build
cd ..
py -m uvicorn dashboard.server:app --host 127.0.0.1 --port 8080
```

Open http://127.0.0.1:8080. Keep the PowerShell server running. If the port is already in use, choose another port in the command and URL. Stop with Ctrl+C. Your previously generated `public_models.db` is read automatically. If absent, run `py lifecycle.py --discover` in a separate terminal and refresh. The existing CLI, database schema and MIT license are unchanged.

## Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dashboard.txt
cd frontend
npm ci
npm run build
cd ..
python -m uvicorn dashboard.server:app --host 127.0.0.1 --port 8080
```

The Next.js static export lives in `frontend/out`; FastAPI serves it and the API from one origin. This is a production build, not a Python file server. `npm run start` is an alternate launcher on systems where `python` is available and dashboard dependencies are installed. For frontend development, start FastAPI on 8080 and run `npm run dev` in frontend (Next development proxy), then open port 3000. Rebuild for production.

## What works

- Dashboard: live database counts, status distribution, source-health breakdown and provider inventory.
- Model master: literal text search, status/provider filters, pagination, bookmark, evidence detail and recent observations.
- Retirement calendar: date-sorted master records with documented retirement dates. Dates can be tentative or past; never infer shutdown from a date alone.
- Migration advisor: documented suggested replacements, not automatic changes.
- Source validation: latest result for each provider/source, requested/final URL, errors and extraction counts.
- History: latest 100 recorded source-check batches.
- My models: browser-local bookmarked identifiers, not synced to the CLI registry.
- Alerts: dated risk review (no email notifications or scheduler).
- Reports: CSV and JSON downloads of the master; filtered download from the catalogue/date/replacement views.
- Settings: database readiness and optional one-at-a-time local scan.

## Local scan opt-in

By default the API is read-only. To enable scanning on your own laptop, stop the server and run:

```powershell
$env:MODEL_GUARD_ENABLE_SCAN = "1"
py -m uvicorn dashboard.server:app --host 127.0.0.1 --port 8080 --no-proxy-headers
```

Go to Settings, choose providers, and click Start scan. The monitor runs in a background thread, updates SQLite, and displays partial outcomes if any sources cannot be parsed. No API credentials required. Keep one worker; do not run the CLI or any other writer concurrently. A server restart interrupts the scan. This action is localhost-host restricted, requires a custom request header, rejects cross-origin requests, and is disabled by default. It is **not** a login/authentication system. Never enable scanning on a public deployment or a shared/untrusted machine. Clear the variable to disable again:

```powershell
Remove-Item Env:MODEL_GUARD_ENABLE_SCAN
```

Alternate database: set `MODEL_GUARD_DATABASE` to an absolute path. The server reads existing databases in SQLite read-only mode outside explicit scans.

## Deploy behind Nginx

Build the frontend, run FastAPI/Uvicorn as an unprivileged service on 127.0.0.1:8080 with scans disabled, and configure TLS and access control at Nginx. The example `deploy/modelguardai.nginx.conf.example` is a template: replace the domain and certificate paths, install valid certificates, configure private access (e.g. basic authentication or VPN) before enabling it. Do not expose private database evidence without review. The example explicitly denies POST requests to scan endpoints. Do not use `--reload`, Next dev, or a public unauthenticated write API in production.

## Tests

```powershell
py -m unittest discover -s tests -v
cd frontend
npm run build
```

The dashboard API tests require dashboard dependencies. Without these dependencies the dashboard module is skipped by the existing offline CLI test suite. Dashboard API tests use temporary synthetic SQLite data; no fixture is shipped as real model evidence. See the changelog and prior LIVE_VALIDATION.md for lifecycle source restrictions. Daily GitHub Actions monitoring is available; email alert delivery, additional provider extraction improvements, code migration and application-level authentication remain future work.
