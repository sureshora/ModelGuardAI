# Live source validation — 25 December 2026

Real HTTPS GETs using the standard-library fetcher and provider allowlists, followed by final-parser replay on the retrieved response bodies; the added Stability Hub catalogue was fetched during the final run. No API keys/inference requests. This is a point-in-time development environment check, not a global availability audit.

Unique provider/model records: **2,618**. Source outcomes: **{'PARSED': 28, 'ERROR': 6, 'NO_MODEL_EVIDENCE': 1}**.

19 of 21 provider profiles yielded model evidence; AWS Bedrock and Alibaba Model Studio failed closed at robots.txt (HTTP 403). The Stability API reference returned no exact model evidence, but its official Hugging Face namespace did. The legacy xAI URL was blocked by a robots.txt HTTP 301; its canonical Grok documentation was parsed.

## Source outcomes

| Provider | Requested URL | Result | Final URL / error | Extracted evidence rows |
|---|---|---|---|---:|
| openai | https://developers.openai.com/api/docs/models/all | PARSED | https://developers.openai.com/api/docs/models/all | 110 |
| openai | https://developers.openai.com/api/docs/deprecations | PARSED | https://developers.openai.com/api/docs/deprecations | 130 |
| openai | https://platform.openai.com/docs/models | PARSED | https://developers.openai.com/api/docs/models | 21 |
| google | https://aistudio.google.com/docs/models | PARSED | https://aistudio.google.com/docs/models | 56 |
| google | https://aistudio.google.com/docs/deprecations | PARSED | https://aistudio.google.com/docs/deprecations | 101 |
| google | https://ai.google.dev/gemini-api/docs/models | PARSED | https://aistudio.google.com/docs/models | 56 |
| anthropic | https://platform.claude.com/docs/en/models/overview | PARSED | https://platform.claude.com/docs/en/models/overview | 24 |
| anthropic | https://platform.claude.com/docs/en/about-claude/model-deprecations | PARSED | https://platform.claude.com/docs/en/about-claude/model-deprecations | 48 |
| groq | https://console.groq.com/docs/models | PARSED | https://console.groq.com/docs/models | 14 |
| groq | https://console.groq.com/docs/deprecations | PARSED | https://console.groq.com/docs/deprecations | 40 |
| mistral | https://docs.mistral.ai/models | PARSED | https://docs.mistral.ai/models | 185 |
| xai | https://docs.grok.com/developers/models | PARSED | https://docs.grok.com/developers/models | 21 |
| xai | https://docs.x.ai/docs/models | ERROR | robots.txt unavailable: HTTP 301 | 0 |
| openrouter | https://openrouter.ai/api/v1/models | PARSED | https://openrouter.ai/api/v1/models | 460 |
| deepseek | https://api-docs.deepseek.com/quick_start/pricing/ | PARSED | https://api-docs.deepseek.com/quick_start/pricing/ | 7 |
| meta | https://huggingface.co/api/models?author=meta-llama&limit=100 | PARSED | https://huggingface.co/api/models?author=meta-llama&limit=100 | 70 |
| azure | https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirement-schedule | PARSED | https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-retirement-schedule | 163 |
| azure | https://learn.microsoft.com/azure/foundry/openai/concepts/retired-models | PARSED | https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/retired-models | 16 |
| bedrock | https://docs.aws.amazon.com/bedrock/latest/userguide/models-supported.html | ERROR | robots.txt unavailable: HTTP 403 | 0 |
| bedrock | https://docs.aws.amazon.com/bedrock/latest/userguide/models.html | ERROR | robots.txt unavailable: HTTP 403 | 0 |
| bedrock | https://docs.aws.amazon.com/bedrock/latest/userguide/model-lifecycle.html | ERROR | robots.txt unavailable: HTTP 403 | 0 |
| cohere | https://docs.cohere.com/docs/models | PARSED | https://docs.cohere.com/docs/models | 132 |
| cohere | https://docs.cohere.com/docs/deprecations | PARSED | https://docs.cohere.com/docs/deprecations | 2 |
| alibaba | https://docs.modelstudio.console.alibabacloud.com/en/model-studio/models | ERROR | robots.txt unavailable: HTTP 403 | 0 |
| alibaba | https://www.alibabacloud.com/help/en/model-studio/product-announcements | ERROR | robots.txt unavailable: HTTP 403 | 0 |
| huggingface | https://huggingface.co/api/models?limit=100 | PARSED | https://huggingface.co/api/models?limit=100 | 100 |
| ollama | https://ollama.com/library | PARSED | https://ollama.com/library | 286 |
| together | https://docs.together.ai/docs/serverless/models | PARSED | https://docs.together.ai/docs/serverless/models | 39 |
| together | https://docs.together.ai/docs/deprecations | PARSED | https://docs.together.ai/docs/deprecations | 383 |
| fireworks | https://docs.fireworks.ai/guides/recommended-models | PARSED | https://docs.fireworks.ai/guides/recommended-models | 56 |
| stability | https://docs.stability.ai/api-reference | NO_MODEL_EVIDENCE | https://docs.stability.ai/api-reference | 0 |
| stability | https://huggingface.co/api/models?author=stabilityai&limit=100 | PARSED | https://huggingface.co/api/models?author=stabilityai&limit=100 | 100 |
| elevenlabs | https://elevenlabs.io/docs/overview/models/ | PARSED | https://elevenlabs.io/docs/overview/models/ | 130 |
| replicate | https://replicate.com/collections/official | PARSED | https://replicate.com/collections/official | 397 |
| perplexity | https://docs.perplexity.ai/docs/agent-api/models | PARSED | https://docs.perplexity.ai/docs/agent-api/models | 136 |

## Model results

| Provider | Unique records | Status counts |
|---|---:|---|
| openai | 176 | DEPRECATED: 42, DISCOVERED: 46, RETIRED: 88 |
| google | 99 | DISCOVERED: 40, MENTIONED: 1, REDIRECTED: 5, RETIRED: 46, SCHEDULED: 7 |
| anthropic | 40 | ACTIVE: 18, DEPRECATED: 2, RETIRED: 20 |
| groq | 51 | CONFLICT: 1, DEPRECATED: 29, DISCOVERED: 12, SCHEDULED: 9 |
| mistral | 116 | DEPRECATED: 44, MENTIONED: 72 |
| xai | 14 | DEPRECATED: 1, DISCOVERED: 12, MENTIONED: 1 |
| openrouter | 460 | DISCOVERED: 460 |
| deepseek | 4 | DISCOVERED: 2, REDIRECTED: 2 |
| meta | 70 | DISCOVERED: 70 |
| azure | 173 | DEPRECATED: 16, DISCOVERED: 7, LEGACY: 2, RETIRED: 17, SCHEDULED: 131 |
| bedrock | 0 |  |
| cohere | 39 | DEPRECATED: 2, DISCOVERED: 37 |
| alibaba | 0 |  |
| huggingface | 100 | DISCOVERED: 100 |
| ollama | 286 | DISCOVERED: 286 |
| together | 389 | CONFLICT: 25, DEPRECATED: 64, DISCOVERED: 31, SCHEDULED: 269 |
| fireworks | 13 | DISCOVERED: 13 |
| stability | 100 | DISCOVERED: 100 |
| elevenlabs | 33 | DEPRECATED: 2, DISCOVERED: 27, MENTIONED: 4 |
| replicate | 396 | DISCOVERED: 396 |
| perplexity | 59 | DISCOVERED: 59 |

These counts include historical models, aliases, version-scoped IDs and repository entries. They are not counts of currently callable models. Conflict records require review. Mistral documentation slugs are MENTIONED, not asserted API IDs. Public-source extraction is deliberately conservative and incomplete. Do not treat missing or blocked sources as retired.

## Offline verification

24 unit tests passed locally, including the six pre-existing tests. Re-run with `python -m unittest discover -s tests -v`.

## Reproduce

Run `python lifecycle.py --discover --validate-sources`. Results change as providers update documentation; exit 2 is expected if any source fails or a conflict is detected.
