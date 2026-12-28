# Security policy

## Reporting vulnerabilities

Please report suspected vulnerabilities privately using GitHub's private vulnerability reporting feature on the repository's Security tab, if enabled. Otherwise contact the repository owner privately. Do not post live credentials, customer information or exploit details in public issues or pull requests.

Include the affected version or commit, a clear description, a minimal reproduction with synthetic data, and any suggested mitigation. Please allow time for investigation and remediation before public disclosure. Do not access other users' systems or data while testing.

## Safe configuration

- Public lifecycle monitoring does not require AI provider credentials. The optional authenticated catalogue CLI reads credentials from environment variables; inject them securely and use least-privilege credentials where possible.
- Never commit API keys, `.env` files, confidential model registries, customer data, production databases or sensitive logs. Rotate any exposed credential immediately and investigate its use.
- Public GitHub Actions artifacts are suitable only for public-source evidence; do not use them to publish private registries or data.
- Keep Codespaces preview ports private. The dashboard is read-only by default; enable local scans only on a trusted localhost environment. Do not expose the write/scan endpoint publicly.
- Use TLS and access controls for hosted dashboards and keep dependencies updated. Follow [DASHBOARD.md](DASHBOARD.md) for deployment.
- Back up SQLite data and use a single writer at a time.

## Scope and limitations

ModelGuardAI records public lifecycle evidence and optionally checks account-visible catalogues. It does not guarantee account-specific inference availability, model retirement, or replacement suitability. Verify evidence and test migration candidates before deploying changes. No automatic production migration is implemented in v2.2.
