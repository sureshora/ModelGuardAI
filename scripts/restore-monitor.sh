#!/usr/bin/env bash
# Restore only a completed public-monitor artifact from the default branch.
# Never overwrite a local master, and do not silently ignore GitHub API failures.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
repo="${GITHUB_REPOSITORY:-sureshora/ModelGuardAI}"
if [[ -e public_models.db || -L public_models.db ]]; then
  echo "Keeping existing public_models.db; no data was overwritten."
  exit 0
fi
command -v gh >/dev/null || { echo "Install/authenticate GitHub CLI (gh) first." >&2; exit 1; }
branch="$(gh api "repos/$repo" --jq '.default_branch')"
if [[ -z "$branch" ]]; then echo "Cannot determine repository default branch." >&2; exit 1; fi
runs="$(gh run list --repo "$repo" --workflow lifecycle-monitor.yml --branch "$branch" --status success --limit 10 --json databaseId --jq '.[].databaseId')"
while read -r run; do
  [[ -n "$run" ]] || continue
  [[ "$run" =~ ^[0-9]+$ ]] || { echo "Unexpected run identifier." >&2; exit 1; }
  artifact="$(gh api "repos/$repo/actions/runs/$run/artifacts" --jq '.artifacts[] | select(.name == "modelguard-lifecycle" and .expired == false) | .id')"
  [[ -n "$artifact" ]] || continue
  tmp="$(mktemp -d "$PWD/.monitor-restore.XXXXXX")"
  trap 'rm -rf "$tmp"' EXIT
  gh run download "$run" --repo "$repo" --name modelguard-lifecycle --dir "$tmp"
  python3 -m scripts.monitor_summary --database "$tmp/public_models.db" --database-only
  # Atomic no-clobber creation protects against a concurrently created local file.
  ln "$tmp/public_models.db" public_models.db
  echo "Restored public_models.db from Actions run $run."
  exit 0
done <<< "$runs"
echo "No unexpired prior monitor artifact found; the next scan will start a new local master."
