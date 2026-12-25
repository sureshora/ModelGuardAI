#!/usr/bin/env python3
"""ModelGuardAI: check which model IDs appear in provider catalogues.

Python 3.9+, standard library only.
A model missing from an account-visible catalogue is NOT proof of retirement.
This does not test inference or perform automatic migrations.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

PROVIDERS = {
    "openai": ("https://api.openai.com/v1/models", "OPENAI_API_KEY"),
    "anthropic": ("https://api.anthropic.com/v1/models", "ANTHROPIC_API_KEY"),
    "google": ("https://generativelanguage.googleapis.com/v1beta/models", "GOOGLE_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1/models", "GROQ_API_KEY"),
    "mistral": ("https://api.mistral.ai/v1/models", "MISTRAL_API_KEY"),
    "xai": ("https://api.x.ai/v1/models", "XAI_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1/models", "OPENROUTER_API_KEY"),
}

def normalize(provider, model):
    return model.removeprefix("models/") if provider == "google" else model

def fetch_models(provider):
    base_url, key_name = PROVIDERS[provider]
    api_key = os.environ.get(key_name)
    if not api_key:
        raise ValueError("Missing API key environment variable " + key_name)
    headers = {"Accept": "application/json"}
    if provider == "anthropic":
        headers.update({"x-api-key": api_key, "anthropic-version": "2023-06-01"})
    elif provider == "google":
        headers["x-goog-api-key"] = api_key
    else:
        headers["Authorization"] = "Bearer " + api_key
    url = base_url
    visited = set()
    ids = set()
    while url:
        if url in visited:
            raise ValueError("Repeated page URL")
        visited.add(url)
        with urlopen(Request(url, headers=headers), timeout=20) as response:
            page = json.load(response)
        data = page.get("models" if provider == "google" else "data")
        if not isinstance(data, list):
            raise ValueError("Unexpected model catalogue format")
        for item in data:
            if isinstance(item, dict):
                raw_id = item.get("name" if provider == "google" else "id")
                if isinstance(raw_id, str):
                    ids.add(normalize(provider, raw_id))
        url = None
        if provider == "google" and page.get("nextPageToken"):
            url = base_url + "?pageToken=" + quote(page["nextPageToken"], safe="")
        elif provider == "anthropic" and page.get("has_more"):
            last_id = page.get("last_id")
            if not last_id:
                raise ValueError("Missing Anthropic pagination cursor")
            url = base_url + "?after_id=" + quote(last_id, safe="")
        elif page.get("next") or page.get("nextPageToken") or page.get("has_more"):
            raise ValueError("Unsupported pagination: incomplete catalogue")
    return ids

def inspect(registry, show_list=False):
    entries = []
    exit_status = 0
    for provider, requested in registry.items():
        try:
            available = fetch_models(provider)
            if show_list:
                print(provider + ":")
                for model in sorted(available):
                    print("  " + model)
            for model in requested:
                status = "LISTED" if normalize(provider, model) in available else "NOT_LISTED"
                print(f"{provider} / {model}: {status}")
                entries.append({"provider": provider, "model": model, "status": status})
                if status == "NOT_LISTED":
                    exit_status = max(exit_status, 1)
        except (HTTPError, URLError, OSError, ValueError, TimeoutError) as exc:
            reason = f"HTTP {exc.code}" if isinstance(exc, HTTPError) else str(exc)
            print(f"{provider}: UNKNOWN ({reason})", file=sys.stderr)
            for model in requested or [None]:
                entries.append({"provider": provider, "model": model, "status": "UNKNOWN", "reason": reason})
            exit_status = 2
    return {"checked_at_utc": datetime.now(timezone.utc).isoformat(), "results": entries}, exit_status

def main(argv=None):
    parser = argparse.ArgumentParser(description="ModelGuardAI model catalogue checker")
    parser.add_argument("--provider", choices=sorted(PROVIDERS))
    parser.add_argument("--model", action="append", default=[], help="repeatable model ID")
    parser.add_argument("--list", action="store_true", help="list provider catalogue")
    parser.add_argument("--registry", help="JSON object mapping providers to model-ID arrays")
    parser.add_argument("--report", help="write report JSON")
    args = parser.parse_args(argv)
    if args.registry:
        if args.provider or args.model or args.list:
            parser.error("--registry cannot be combined with --provider, --model or --list")
        try:
            with open(args.registry, encoding="utf-8") as f:
                registry = json.load(f)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        if not isinstance(registry, dict) or not registry:
            parser.error("registry must be a non-empty JSON object")
        for provider, models in registry.items():
            if provider not in PROVIDERS or not isinstance(models, list) or any(not isinstance(x, str) for x in models):
                parser.error("each provider must be supported and map to a list of model IDs")
    else:
        if not args.provider or not (args.model or args.list):
            parser.error("use --provider with --model or --list, or use --registry")
        registry = {args.provider: args.model}
    report, status = inspect(registry, show_list=args.list)
    if args.report:
        try:
            with open(args.report, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2)
                f.write("\n")
        except OSError as exc:
            print(f"Cannot save report: {exc}", file=sys.stderr)
            return 2
    return status

if __name__ == "__main__":
    sys.exit(main())
