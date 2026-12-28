# Roadmap

## Implemented — v2.2

- Authenticated account-visible catalogue checks for seven providers, with JSON registry and reports.
- Public-source discovery and lifecycle evidence across 21 provider configurations, without API keys.
- Documented deprecation, retirement, scope, dates and replacement evidence where available.
- SQLite model master, timestamped source checks, observation history and JSON/CSV reports.
- Next.js dashboard and FastAPI backend for browsing models, evidence, history, source health and downloads.
- Daily and manual GitHub Actions monitoring, validated artifacts and history restoration.
- Private GitHub Codespaces dashboard preview and offline automated tests.

Public-source evidence is not proof of live inference availability. Coverage varies by provider; missing evidence is not proof of retirement.

## Proposed future enhancements

1. Broader and more reliable official lifecycle evidence extraction and provider coverage.
2. Optional, low-cost authenticated inference probes for configured model IDs, including model-not-found responses and capability checks.
3. Email, Telegram and webhook notifications, with configurable thresholds and deduplication.
4. Capability- and budget-aware fallback candidates, pre-approved and validated against the same test prompts.
5. Agent-generated migration pull requests with regression tests, human approval and documented rollback.
6. Configurable retirement-date reminders and retention policies.

Inference probes, notification delivery, automatic production model switching and migration PR generation are not implemented in v2.2. They are proposed enhancements, not release commitments.
