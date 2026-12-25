# ModelGuardAI

**AI Model Lifecycle Monitor — v1.0**

Copyright (c) 2026 AdmnWizard AI LLC. Licensed under MIT; see [LICENSE](LICENSE).

Monitor model IDs used by your applications against seven providers' model catalogues. **LISTED** means the ID appears in the account-visible catalogue; **NOT_LISTED** is not proof of global model retirement; **UNKNOWN** means the check failed.

> This version does **not** perform inference tests, read official retirement calendars, send alerts, or change application code.

## Quick installation

Requires **Python 3.9+**, internet access, and provider API keys. No third-party Python packages.

### Windows PowerShell

```powershell
git clone https://github.com/sureshora/ModelGuardAI.git
cd ModelGuardAI
py --version
$env:OPENAI_API_KEY="YOUR_API_KEY"
py modelguard.py --provider openai --list
py modelguard.py --provider openai --model gpt-4o --report report.json
```

### Linux (AlmaLinux or Ubuntu)

```bash
git clone https://github.com/sureshora/ModelGuardAI.git
cd ModelGuardAI
python3 --version
export OPENAI_API_KEY='YOUR_API_KEY'
python3 modelguard.py --provider openai --model gpt-4o
```

Ensure `python3` is version 3.9 or newer, and use a secure secret manager or environment injection for scheduled services.

### Multiple providers

Copy `model_registry.example.json` to `model_registry.json`, replace example model IDs with your actual IDs, configure the relevant environment variables, then run:

```bash
python3 modelguard.py --registry model_registry.json --report model_report.json
```

## Supported providers / key names

| Provider | CLI value | Environment variable |
|---|---|---|
| OpenAI | `openai` | `OPENAI_API_KEY` |
| Anthropic | `anthropic` | `ANTHROPIC_API_KEY` |
| Google Gemini | `google` | `GOOGLE_API_KEY` |
| Groq | `groq` | `GROQ_API_KEY` |
| Mistral | `mistral` | `MISTRAL_API_KEY` |
| xAI | `xai` | `XAI_API_KEY` |
| OpenRouter | `openrouter` | `OPENROUTER_API_KEY` |

## Exit codes

- `0` — checks completed without missing IDs
- `1` — at least one model ID was not listed
- `2` — a catalogue check failed or report could not be saved

## More information

See [USER_MANUAL.md](USER_MANUAL.md) for examples, how to schedule periodic checks, and interpretation guidance. See [ROADMAP.md](ROADMAP.md) for future features. Run `python3 -m unittest discover -s tests` for offline tests.

## No-key public monitoring (preview)

See [Public monitoring guide](PUBLIC_MONITOR.md). Run `python public_monitor.py --registry model_registry.json`. Public mentions are evidence, not proof of operational availability or retirement.
