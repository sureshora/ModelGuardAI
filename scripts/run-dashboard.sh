#!/usr/bin/env bash
# Production build served by FastAPI, not a development server.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
if [[ ! -x .venv/bin/python || ! -f frontend/out/index.html ]]; then
  echo "Run bash scripts/setup-codespace.sh first." >&2
  exit 1
fi
# Only Codespaces needs a non-loopback listener. Keep the forwarded port private.
# Disable web-triggered scans here; use the terminal or GitHub Actions instead.
host=127.0.0.1
if [[ "${CODESPACES:-}" == "true" ]]; then host=0.0.0.0; fi
export MODEL_GUARD_ENABLE_SCAN=0
exec .venv/bin/python -m uvicorn dashboard.server:app --host "$host" --port "${PORT:-8080}" --no-proxy-headers
