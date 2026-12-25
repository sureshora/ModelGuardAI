# Public-source lifecycle monitoring — v2.0

Python 3.9+; standard library only. **No API key, SDK, account or inference calls required.** A public listing is not proof that a particular account, region or application can invoke a model.

## Start on Windows

```powershell
git pull origin main
py lifecycle.py --discover --validate-sources
py lifecycle.py --providers openai google --discover --report lifecycle_report.json
Copy-Item model_registry.example.json model_registry.json
py lifecycle.py --registry model_registry.json --csv lifecycle_report.csv
```

Linux/macOS: use `python3` in place of `py`, and `cp` instead of `Copy-Item`.

The registry maps provider identifiers to arrays of exact IDs. Omit the registry to discover all configured providers. With a registry, only its providers and tracked IDs are checked unless `--discover` is added; with `--discover` all providers are scanned by default. Use `--providers` to select a subset. Previously discovered IDs in the selected providers remain tracked in the SQLite master.

The old `python public_monitor.py --registry model_registry.json` command retains its list-shaped MENTIONED/UNVERIFIED output; use `--lifecycle` or `--discover` to opt into the new engine. The authenticated `modelguard.py` CLI is unchanged.

## Provider coverage

| Provider ID | Discovery source | Lifecycle support |
|---|---|---|
| openai | Official model links | Official API shutdown/deprecation tables |
| google | Gemini model links and IDs | Gemini deprecation tables; earliest dates; aliases |
| anthropic | Claude model overview | Explicit model state and retirement history |
| groq | Official model tables | Deprecation notices and announced shutdown dates |
| mistral | Model documentation slugs/API identifiers | Deprecation/retirement schedule; floating latest aliases excluded |
| xai | Grok pricing tables | Explicit deprecated voice entry; other statuses unverified |
| openrouter | Public JSON model catalogue | Catalogue only; no inferred retirement |
| deepseek | Pricing model IDs | Explicit legacy alias routing notice |
| meta | Official meta-llama Hugging Face namespace | Repository discovery, not hosted API retirement |
| azure | Foundry lifecycle table | Version-scoped retirement schedule and retired list |
| bedrock | AWS official documentation | Structured model rows where present; robots restrictions may block |
| cohere | Model tables | Official deprecation tables |
| alibaba | Model Studio catalogue and announcements | Structured model rows where present; prose notices require manual review |
| huggingface | First 100 public Hub records | Repository discovery only |
| ollama | Public library links | Library discovery only (not locally installed models) |
| together | Serverless model IDs | Scheduled removals and historical tables; dedicated endpoints differ |
| fireworks | Recommended model links | Catalogue subset; no inferred retirement |
| stability | API reference and first 100 official stabilityai Hub records | Repository discovery only; not endpoint availability |
| elevenlabs | Models overview | Explicit deprecated model/removal statements |
| replicate | Official collection links | Collection discovery only |
| perplexity | Agent API catalogue | Catalogue only; no inferred retirement |

Source list and allowlisted hosts are defined in `lifecycle.py`. Some providers do not publish a machine-readable lifecycle feed. There is no claim of complete model inventory. JSON list limits, documentation subsets, changing layouts and robots restrictions are intentional limits. Source evidence is public-source only, not inference tests. For Azure use e.g. `gpt-4o@2024-05-13` (version-specific). For Meta and Stability Hub entries, use the namespace/repository ID.

## Outputs

- `lifecycle_report.json`: timestamp, model results, status, evidence, source URL, date, recommended replacement, scope, source digest, and change indicator; each source includes requested/final URL, redirect chain, extraction count and error.
- `public_models.db`: SQLite `model_master` (unique provider/model, first seen, last checked, last seen, last documented status), `lifecycle_observations` (all extracted evidence), `source_checks` (fetch outcomes). Legacy `observations` table is preserved if present.
- Optional `--csv lifecycle_report.csv`: model results.

| Status | Meaning |
|---|---|
| DISCOVERED | Model identifier or documented catalogue link found. Not a guarantee of API access. |
| MENTIONED | Identifier mentioned in public docs, or documentation slug (check scope). |
| ACTIVE | Provider explicitly marks the model active. Not account-specific availability. |
| LEGACY | Provider explicitly uses legacy or mixed legacy terminology. |
| SCHEDULED | Announced retirement/removal date; does not assert shutdown, even after the date passes. |
| DEPRECATED | Provider explicitly reports deprecation; date may be announced. |
| RETIRED | Explicit retired/shutdown status or provider-defined retired section for the specific ID/version. |
| REDIRECTED | Provider states that a legacy identifier routes to another model; not a claim that requests fail. |
| CONFLICT | Inconsistent documented dates or incompatible explicit statuses; review underlying evidence. |
| UNVERIFIED | No exact evidence or source could not be parsed; not proof of retirement. |

Missing models or inaccessible sources never automatically become retired. Current ambiguous/unverified results are separate from the last documented state in the master. `changed` compares with that last documented state. Check the `scope` and all source errors before taking action. A recommended replacement may include text and conditions, not a drop-in API ID. **Do not auto-rewrite production code** from these records: test compatibility, permissions, cost, output quality and obtain approval first.

Exit codes: 0 = parsed sources and no lifecycle warning; 1 = documented lifecycle warning (deprecated, scheduled, retired, redirected); 2 = source error, no evidence, unverified or conflict (takes precedence). Run even if a source fails; reports are still generated. `--validate-sources` additionally probes legacy OpenAI, Google and xAI documentation URLs.

## Periodic runs

Windows Task Scheduler: create a daily task calling `py.exe` with arguments `lifecycle.py --discover --validate-sources --report lifecycle_report.json`. Set **Start in** to the repository directory. On Linux, run the same command using a cron or systemd timer, with an absolute working directory. Use a single scheduled writer; retain SQLite backups and review nonzero exit codes. Automatic email notifications and live application migration are not included.

## Security

HTTPS-only allowlists per provider, checked before each request and redirect. Redirects are bounded; destination robots permission is checked before fetch. Robots 403, redirect, or network failure stops the request; no bypass. Bounded response sizes and timeouts; fetched text is data, never executed. SQLite uses parameterized queries. No secrets sent. The monitor is not an inference health check.

## Tests and validation

```bash
python3 -m unittest discover -s tests -v
python3 lifecycle.py --discover --validate-sources
```

Offline fixtures cover all 21 provider configurations, lifecycle semantics, redirects, SQLite retention and registry handling. See [LIVE_VALIDATION.md](LIVE_VALIDATION.md) for the observed run and limitations.
