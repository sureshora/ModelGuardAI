# ModelGuardAI User Manual

## Purpose
Version 1.0 checks account-visible AI model catalogues. It cannot determine independently whether a model is officially deprecated or retired. It does not execute model inference, send alerts, or rewrite code.

## Requirements
- Python 3.9 or newer; no additional pip packages
- Internet connectivity
- Provider API key(s) with permission to list models
- Git, if cloning the repository

## Windows installation
1. Open PowerShell.
2. Run `git clone https://github.com/sureshora/ModelGuardAI.git`.
3. Run `cd ModelGuardAI`.
4. Verify Python: `py --version`.
5. Set your API key for the session: `$env:OPENAI_API_KEY="YOUR_API_KEY"`.
6. Run `py modelguard.py --provider openai --list`.
7. Check a particular model: `py modelguard.py --provider openai --model gpt-4o`.

## AlmaLinux installation
1. Install Git and Python 3.9+ using your distribution packages.
2. Clone: `git clone https://github.com/sureshora/ModelGuardAI.git`.
3. Enter folder: `cd ModelGuardAI`.
4. Set key: `export OPENAI_API_KEY='YOUR_API_KEY'`.
5. Check: `python3 modelguard.py --provider openai --model gpt-4o`.

## Central master registry
Copy `model_registry.example.json` to `model_registry.json`, modify the list of model IDs to match your deployments, then run:

```bash
python3 modelguard.py --registry model_registry.json --report model_report.json
```

The registry's keys are provider CLI names. The report contains a UTC check timestamp and results.

## Commands
- `--provider openai`: choose a provider
- `--list`: print the models returned by a provider
- `--model MODEL_ID`: check an ID; repeat to check several
- `--registry FILE`: check JSON registry entries
- `--report FILE`: save a JSON report
- `--help`: available options

## Interpreting status
- `LISTED`: returned in the model listing; no guarantee your inference request will work.
- `NOT_LISTED`: ID absent from the listing. Possible causes include retirement, renamed ID or account restrictions.
- `UNKNOWN`: the API check failed (invalid credentials, network issue, permissions, endpoint changes, etc.).

## Scheduling checks
Example Linux cron schedule, once every six hours (edit absolute paths and configure credentials securely in the scheduled environment):

```cron
0 */6 * * * /usr/bin/python3 /opt/ModelGuardAI/modelguard.py --registry /opt/ModelGuardAI/model_registry.json --report /opt/ModelGuardAI/model_report.json >> /opt/ModelGuardAI/monitor.log 2>&1
```

Ensure `/usr/bin/python3` is Python 3.9+ and directory is writable. The report is overwritten on each run. Automatic notifications and retirement date checks are planned, not shipped.

## Security
Do not commit real API keys or model registry files containing sensitive information. Prefer a secret manager in production. Rotate keys if exposed. Avoid publishing error responses containing credentials.

## Tests
`python3 -m unittest discover -s tests -v`

These mock catalogue data and do not call live providers.


## Public-source lifecycle monitoring (v2.0)

Run `py lifecycle.py --discover --validate-sources` on Windows, or `python3 lifecycle.py --discover --validate-sources` on Linux/macOS. No API keys are required. See [PUBLIC_MONITOR.md](PUBLIC_MONITOR.md) for provider IDs, registry format, SQLite, CSV, scheduling, and safe status interpretation. The original authenticated commands above remain supported.
