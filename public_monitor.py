"""Public documentation evidence monitor; no API keys required."""
from contextlib import closing
import argparse
import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser
from urllib.parse import urlsplit

SOURCES = {
    "openai": "https://platform.openai.com/docs/models",
    "google": "https://ai.google.dev/gemini-api/docs/models",
    "anthropic": "https://docs.anthropic.com/en/docs/about-claude/models/overview",
    "groq": "https://console.groq.com/docs/models",
    "mistral": "https://docs.mistral.ai/",
    "xai": "https://docs.x.ai/",
    "openrouter": "https://openrouter.ai/models",
}
AGENT = "ModelGuardAI"
class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)
    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

def fetch(url):
    origin = urlsplit(url)
    robots = RobotFileParser(origin.scheme + "://" + origin.netloc + "/robots.txt")
    with urlopen(Request(robots.url, headers={"User-Agent": AGENT}), timeout=15) as r:
        robots.parse(r.read(1000000).decode("utf-8", errors="replace").splitlines())
    if not robots.can_fetch(AGENT, url):
        raise ValueError("robots.txt disallows access")
    with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=20) as r:
        if urlsplit(r.geturl()).netloc != origin.netloc:
            raise ValueError("Source redirected to another host: " + r.geturl() + "; review source configuration")
        raw = r.read(4000001)
        if len(raw) > 4000000:
            raise ValueError("Source exceeds size limit")
    parser = PageText()
    parser.feed(raw.decode("utf-8", errors="replace"))
    return " ".join(" ".join(parser.parts).split())

def classify(model, page):
    match = re.search(r"(?<![\w.-])" + re.escape(model) + r"(?![\w.-])", page)
    return ("MENTIONED", page[max(0, match.start()-100):match.end()+100]) if match else ("UNVERIFIED", "")

def monitor(registry, database):
    now = datetime.now(timezone.utc).isoformat()
    results = []
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS observations (checked_at TEXT, provider TEXT, model TEXT, status TEXT, source TEXT, evidence TEXT, digest TEXT)")
        for provider, models in registry.items():
            source = SOURCES[provider]
            try:
                page = fetch(source)
                error = None
            except (OSError, ValueError) as exc:
                page, error = "", str(exc)
            for model in models:
                status, evidence = classify(model, page) if error is None else ("UNVERIFIED", "")
                digest = hashlib.sha256(evidence.encode()).hexdigest()
                previous = db.execute("SELECT status,digest FROM observations WHERE provider=? AND model=? ORDER BY rowid DESC LIMIT 1", (provider,model)).fetchone()
                row = dict(provider=provider, model=model, status=status, source=source, evidence=evidence, checked_at=now, changed=previous is not None and previous != (status,digest))
                if error is not None:
                    row["error"] = error
                db.execute("INSERT INTO observations VALUES (?,?,?,?,?,?,?)", (now,provider,model,status,source,evidence,digest))
                results.append(row)
    return results

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry", required=True)
    p.add_argument("--database", default="public_models.db")
    p.add_argument("--report", default="public_report.json")
    a = p.parse_args()
    try:
        with open(a.registry, encoding="utf-8") as f:
            registry = json.load(f)
    except (OSError, ValueError) as exc:
        p.error(f"Cannot read registry: {exc}. Copy model_registry.example.json to model_registry.json.")
    if not isinstance(registry, dict) or not registry or any(k not in SOURCES or not isinstance(v,list) or not v or any(not isinstance(m,str) or not m.strip() for m in v) for k,v in registry.items()):
        p.error("Expected supported provider names mapped to nonempty model ID arrays")
    rows = monitor(registry,a.database)
    with open(a.report,"w",encoding="utf-8") as f:
        json.dump(rows,f,indent=2)
    for row in rows:
        print(row["provider"],row["model"],row["status"],"CHANGED" if row["changed"] else "")
    return 2 if any(r["status"]=="UNVERIFIED" for r in rows) else 0

if __name__ == "__main__":
    raise SystemExit(main())
