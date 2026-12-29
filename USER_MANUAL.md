# ModelGuardAI user manual — v2.2

Developed by AdmnWizard AI LLC. Licensed under [MIT](LICENSE).

ModelGuardAI helps developers discover public model information and review documented lifecycle risks. It can run without AI API keys, and an optional legacy CLI checks account-visible provider catalogues. Neither mode runs inference. Email notifications, automatic fallback switching and migration pull requests are planned, not currently implemented.

## Choose a run mode

| Mode | Requirements | AI API keys |
| --- | --- | --- |
| Public monitoring CLI | Python 3.9+, network access | No |
| Authenticated catalogue CLI | Python 3.9+, network access, catalogue permissions | Yes |
| Web dashboard | Python 3.10+, Node.js 20.9+, npm, database | No |
| GitHub Actions | GitHub, Actions enabled | No |
| GitHub Codespaces | GitHub, Codespaces allowance | No |

For GitHub-hosted monitoring and previews, see [GITHUB_RUN_MODE.md](GITHUB_RUN_MODE.md). Usage and costs depend on the account's allowance.

## 1. Install and run public monitoring

Windows PowerShell:

```powershell
git clone https://github.com/sureshora/ModelGuardAI.git
cd ModelGuardAI
py --version
py lifecycle.py --discover --validate-sources --csv lifecycle_report.csv
```

Linux/macOS: use `python3` instead of `py`. This creates or updates `public_models.db` and writes `lifecycle_report.json` and the requested CSV. See [PUBLIC_MONITOR.md](PUBLIC_MONITOR.md) for all 21 configured provider IDs, coverage limitations, commands and source validation.

Examples:

```powershell
py lifecycle.py --providers openai google --discover
Copy-Item model_registry.example.json model_registry.json
py lifecycle.py --registry model_registry.json --csv my_models.csv
py lifecycle.py --help
```

Edit the private registry before running it. The JSON object maps provider IDs to arrays of exact model identifiers; use only those actually configured in your own projects. Do not commit confidential registries.

## 2. Interpret the data

The SQLite master stores the last documented state, source checks and lifecycle observations. JSON/CSV reports represent the latest command's scan results.

| Status | Interpretation |
| --- | --- |
| DISCOVERED or MENTIONED | Model appears in a public source; inference is not verified. |
| ACTIVE or LEGACY | Provider explicitly describes the model accordingly. |
| SCHEDULED or DEPRECATED | Documented retirement/removal announcement or deprecation; review the evidence. |
| RETIRED | Explicit retirement/shutdown evidence for the particular model or version. |
| REDIRECTED | Provider documents redirection to another model. |
| CONFLICT or UNVERIFIED | Conflicting or insufficient evidence; do not infer retirement. |

Public CLI exit codes: 0 = no reported lifecycle risk or incomplete evidence; 1 = lifecycle warning; 2 = incomplete evidence, conflict, source or fatal error. Inspect reports and source errors. A green GitHub Actions run indicates verified outputs, not availability of all models.

## 3. Run the dashboard

From the repository root in Windows PowerShell:

```powershell
py -m pip install -r requirements-dashboard.txt
cd frontend
npm ci
npm run build
cd ..
py -m uvicorn dashboard.server:app --host 127.0.0.1 --port 8080
```

Open http://127.0.0.1:8080. Run a public scan first if the database is absent; refresh after the scan completes. Dashboard features include model search, evidence, retirement calendar, replacement suggestions, provider/source health, historical batches, browser-local watchlist and CSV/JSON downloads. The dated Alerts view is a risk review, not a notification service.

Linux/macOS: use a Python virtual environment and `python` in place of `py`. See [DASHBOARD.md](DASHBOARD.md) for optional local scanning, Nginx deployment, and testing. Keep scans disabled on public servers.

## 4. Run on GitHub

Open [Public lifecycle monitor](https://github.com/sureshora/ModelGuardAI/actions/workflows/lifecycle-monitor.yml), select Run workflow on main, inspect the completed Summary, and download the modelguard-lifecycle artifact containing the SQLite master and JSON/CSV reports.

The workflow is scheduled daily at 12:17 UTC, subject to GitHub scheduling and settings. Retention is configured for 30 days; retain backups for longer history.

For a private Codespaces dashboard, select Code > Codespaces and create a codespace on main. After setup:

```bash
bash scripts/restore-monitor.sh
bash scripts/run-dashboard.sh
```

Open private forwarded port 8080. If no snapshot is available, use `.venv/bin/python lifecycle.py --discover --validate-sources --csv lifecycle_report.csv` first. Actions and Codespaces have separate database copies. The restore script does not overwrite an existing database. Stop the Codespace when finished. See [GITHUB_RUN_MODE.md](GITHUB_RUN_MODE.md).

## 5. Optional authenticated catalogue checks

Set an environment variable in your own session, using a real credential securely:

```powershell
$env:OPENAI_API_KEY="YOUR_API_KEY"
py modelguard.py --provider openai --list
py modelguard.py --provider openai --model gpt-4o --report report.json
py modelguard.py --registry model_registry.json --report model_report.json
```

The example model ID is illustrative, not a claim of current availability. Supported authenticated providers and environment variables are documented in [README.md](README.md).

LISTED means present in the account-visible catalogue. NOT_LISTED does not establish retirement. UNKNOWN means the check failed. Authenticated exit codes: 0 = successful without missing IDs, 1 = at least one missing ID, 2 = check or report failure.

## 6. Scheduling, troubleshooting and security

- For local scheduling use Windows Task Scheduler or a Linux cron/systemd timer, with an absolute repository working directory and one database writer at a time.
- If a public source fails, inspect Source Validation and the JSON evidence; do not bypass robots restrictions.
- If port 8080 is busy, choose another local port. If the frontend is missing, rerun the production build.
- Back up the SQLite database before replacing it; stop concurrent writers.
- Do not commit credentials, private registries or reports containing sensitive information. Keep forwarded dashboards private. Read [SECURITY.md](SECURITY.md).

## 7. Verification and contribution

```bash
python -m unittest discover -s tests -v
```

Dashboard tests require dashboard dependencies. Offline tests use synthetic evidence; they do not verify live inference. See [CONTRIBUTING.md](CONTRIBUTING.md) for full validation commands. Review the current [GitHub Actions status](https://github.com/sureshora/ModelGuardAI/actions) before release.

For improvements or questions, open an issue or pull request with non-sensitive reproduction steps. Refer to [SECURITY.md](SECURITY.md) for private vulnerability reporting.
