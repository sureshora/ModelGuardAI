"""Verify scanner output and summarize monitoring outcomes without masking errors."""
import argparse
from contextlib import closing
from collections import Counter
import json
import os
from pathlib import Path
import sqlite3

TABLES = {"model_master", "source_checks", "lifecycle_observations"}


def validate_database(path):
    """Inspect an existing SQLite file without creating or modifying it."""
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError("Expected a SQLite database file")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed")
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not TABLES <= tables:
            raise ValueError("Missing expected lifecycle tables")
    return path


def summarize(path, report_path, csv_path, code):
    path = validate_database(path)
    if code not in (0, 1, 2):
        raise ValueError("Unexpected monitor exit code")
    report = json.loads(Path(report_path).read_text(encoding="utf-8"))
    sources, rows, stamp = report["sources"], report["models"], report["checked_at"]
    if not isinstance(sources, list) or not sources or not isinstance(rows, list) or not isinstance(stamp, str):
        raise ValueError("Incomplete lifecycle report")
    if Path(csv_path).stat().st_size == 0:
        raise ValueError("CSV report is empty")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        verified = db.execute("SELECT COUNT(*) FROM source_checks WHERE checked_at=?", (stamp,)).fetchone()[0]
        if verified != len(sources):
            raise ValueError("Report does not match the persisted source-check batch")
        master_count = db.execute("SELECT COUNT(*) FROM model_master").fetchone()[0]
    states = Counter(s["state"] for s in sources)
    issues = sum(n for state, n in states.items() if state != "PARSED")
    outcome = {0: "COMPLETED", 1: "LIFECYCLE REVIEW", 2: "PARTIAL / UNVERIFIED"}[code]
    lines = [
        "# ModelGuardAI public-source monitor",
        "",
        f"**Outcome:** {outcome} (scanner exit {code})",
        "",
        f"- UTC check: {stamp}",
        f"- Provider profiles checked: {len(set(s['provider'] for s in sources))}",
        f"- Source checks: {len(sources)}",
        f"- Parsed sources: {states['PARSED']}",
        f"- Source retrieval/errors: {states['ERROR']}",
        f"- Sources without model evidence: {states['NO_MODEL_EVIDENCE']}",
        f"- Non-parsed source checks: {issues}",
        f"- Model records checked this run: {len(rows)}",
        f"- Cumulative documented master records: {master_count}",
        "",
        "The artifacts contain public documentation evidence, not proof of live inference availability. "
        "Review source errors, unverified records, dates and conflicts before making migration decisions.",
    ]
    if not states["PARSED"]:
        lines += ["", "**Warning:** No sources were parsed. Do not infer any retirement from this run."]
    return "\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--database", default="public_models.db")
    p.add_argument("--report", default="lifecycle_report.json")
    p.add_argument("--csv", default="lifecycle_report.csv")
    p.add_argument("--scanner-exit", type=int, choices=(0, 1, 2))
    p.add_argument("--database-only", action="store_true")
    a = p.parse_args()
    try:
        if a.database_only:
            validate_database(a.database)
            print("SQLite lifecycle database verified.")
            return
        if a.scanner_exit is None:
            p.error("--scanner-exit is required unless --database-only is selected")
        summary = summarize(a.database, a.report, a.csv, a.scanner_exit)
        print(summary)
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                f.write(summary)
        if a.scanner_exit:
            print("::warning::Scanner returned lifecycle review or incomplete evidence; inspect the summary and artifacts.")
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
