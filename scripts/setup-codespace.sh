#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dashboard.txt
npm --prefix frontend ci --no-audit --no-fund
NEXT_TELEMETRY_DISABLED=1 npm --prefix frontend run build
printf '\nReady. Run: bash scripts/restore-monitor.sh (optional)\n'
printf 'Then: bash scripts/run-dashboard.sh\n'
