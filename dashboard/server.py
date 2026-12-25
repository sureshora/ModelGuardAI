"""Serve the existing ModelGuardAI data and a locally built Next.js export."""
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock, Thread
from urllib.parse import urlsplit
import csv
import io
import json
import os
import sqlite3

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import lifecycle

ROOT = Path(__file__).resolve().parent.parent
STATUSES = list(lifecycle.RANK)
MODEL_COLUMNS = "provider, model, first_seen, last_checked, last_seen, status, source, evidence, retirement_date, replacement, scope, digest"


class ScanInput(BaseModel):
    providers: list[str] = Field(min_length=1, max_length=21)
    validate_sources: bool = False


def create_app(database=None, *, enable_scan=None, static=True, scanner=None):
    database = Path(database or os.getenv("MODEL_GUARD_DATABASE", ROOT / "public_models.db")).resolve()
    enable_scan = (os.getenv("MODEL_GUARD_ENABLE_SCAN") == "1") if enable_scan is None else enable_scan
    codespaces = os.getenv("CODESPACES") == "true"
    # Keep forwarded previews read-only even if a previous local opt-in is set.
    if codespaces:
        enable_scan = False
    scanner = scanner or lifecycle.run
    app = FastAPI(title="ModelGuardAI Dashboard", version="2.2.0")
    lock = Lock()
    scan_state = {"state": "idle", "started_at": None, "finished_at": None, "error": None, "models": None, "source_errors": None}

    def read_db():
        if not database.is_file():
            return None
        try:
            db = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=10)
            db.row_factory = sqlite3.Row
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"model_master", "source_checks", "lifecycle_observations"} <= tables:
                db.close()
                return None
            return db
        except sqlite3.Error as exc:
            raise HTTPException(503, "Cannot read the model database") from exc

    def query(sql, params=()):
        db = read_db()
        if db is None:
            return []
        with closing(db):
            try:
                return [dict(r) for r in db.execute(sql, params)]
            except sqlite3.Error as exc:
                raise HTTPException(503, "Database query unavailable") from exc

    def latest_sources():
        return query("""SELECT s.* FROM source_checks s JOIN
          (SELECT provider, requested, MAX(rowid) AS latest_id FROM source_checks GROUP BY provider, requested) l
          ON s.rowid=l.latest_id ORDER BY s.provider, s.requested""")

    def filters(q, provider, status, dated=False, replacements=False):
        clauses, params = [], []
        if provider:
            if provider not in lifecycle.PROVIDERS:
                raise HTTPException(400, "Unknown provider")
            clauses.append("provider=?")
            params.append(provider)
        if status:
            if status not in STATUSES:
                raise HTTPException(400, "Unknown status")
            clauses.append("status=?")
            params.append(status)
        if q:
            # Treat search terms literally; no SQL wildcard injection.
            escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            clauses.append("(model LIKE ? ESCAPE '\\' OR provider LIKE ? ESCAPE '\\')")
            params.extend(["%"+escaped+"%"]*2)
        if dated:
            clauses.append("retirement_date IS NOT NULL AND retirement_date != ''")
        if replacements:
            clauses.append("replacement IS NOT NULL AND replacement != ''")
        return " WHERE " + " AND ".join(clauses) if clauses else "", params

    @app.get("/api/health")
    def health():
        db = read_db()
        if db is not None:
            db.close()
        return {"ready": db is not None, "version": app.version, "scan_enabled": enable_scan, "database": database.name, "runtime": "codespaces" if codespaces else "local"}

    @app.get("/api/summary")
    def summary():
        counts = {r["status"]: r["n"] for r in query("SELECT status,COUNT(*) n FROM model_master GROUP BY status")}
        grouped = {r["provider"]: r["n"] for r in query("SELECT provider,COUNT(*) n FROM model_master GROUP BY provider")}
        sources = latest_sources()
        providers = []
        for provider in lifecycle.PROVIDERS:
            checks = [s for s in sources if s["provider"] == provider]
            parsed = sum(s["state"] == "PARSED" for s in checks)
            state = "PARSED" if checks and parsed == len(checks) else "PARTIAL" if parsed else "UNVERIFIED" if checks else "NOT_CHECKED"
            providers.append({"provider": provider, "models": grouped.get(provider, 0), "state": state, "parsed": parsed, "sources": len(checks), "last_checked": max((s["checked_at"] for s in checks), default=None)})
        return {"models": sum(counts.values()), "counts": counts, "providers": providers,
                "source_counts": {state: sum(s["state"] == state for s in sources) for state in ("PARSED", "ERROR", "NO_MODEL_EVIDENCE")},
                "last_checked": max((s["checked_at"] for s in sources), default=None),
                "documented_states": True}

    @app.get("/api/models")
    def models(q: str = Query("", max_length=200), provider: str = "", status: str = "", page: int = Query(1, ge=1, le=100000), limit: int = Query(25, ge=1, le=100), dated: bool = False, replacements: bool = False):
        where, params = filters(q, provider, status, dated, replacements)
        total = query("SELECT COUNT(*) n FROM model_master"+where, params)
        order = "retirement_date, provider, model" if dated else "provider, model"
        rows = query("SELECT "+MODEL_COLUMNS+" FROM model_master"+where+" ORDER BY "+order+" LIMIT ? OFFSET ?", [*params, limit, (page-1)*limit])
        return {"count": total[0]["n"] if total else 0, "page": page, "limit": limit, "items": rows}

    @app.get("/api/model")
    def model(provider: str, model: str = Query(..., max_length=200)):
        rows = query("SELECT "+MODEL_COLUMNS+" FROM model_master WHERE provider=? AND model=?", (provider, model))
        if not rows:
            raise HTTPException(404, "Model not found")
        history = query("SELECT * FROM lifecycle_observations WHERE provider=? AND model=? ORDER BY rowid DESC LIMIT 50", (provider, model))
        return {"model": rows[0], "history": history}

    @app.get("/api/sources")
    def sources():
        return {"items": latest_sources()}

    @app.get("/api/history")
    def history():
        return {"items": query("""SELECT checked_at, COUNT(*) AS sources,
          SUM(CASE WHEN state='PARSED' THEN 1 ELSE 0 END) AS parsed,
          SUM(CASE WHEN state='ERROR' THEN 1 ELSE 0 END) AS errors,
          SUM(CASE WHEN state='NO_MODEL_EVIDENCE' THEN 1 ELSE 0 END) AS no_evidence,
          COUNT(DISTINCT provider) AS providers
          FROM source_checks GROUP BY checked_at ORDER BY checked_at DESC LIMIT 100""")}

    @app.get("/api/export")
    def export(format: str = "csv", q: str = Query("", max_length=200), provider: str = "", status: str = "", dated: bool = False, replacements: bool = False):
        where, params = filters(q, provider, status, dated, replacements)
        rows = query("SELECT "+MODEL_COLUMNS+" FROM model_master"+where+" ORDER BY provider, model", params)
        if format == "json":
            return Response(json.dumps(rows, ensure_ascii=False, indent=2), media_type="application/json", headers={"Content-Disposition": 'attachment; filename="model_master.json"'})
        if format != "csv":
            raise HTTPException(400, "Expected csv or json")
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=MODEL_COLUMNS.split(", "))
        writer.writeheader()
        writer.writerows({k: "'"+v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v for k,v in row.items()} for row in rows)
        return Response(output.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="model_master.csv"'})

    @app.get("/api/scan")
    def scan_status():
        with lock:
            return dict(scan_state, enabled=enable_scan)

    @app.post("/api/scan", status_code=202)
    def scan(req: ScanInput, request: Request):
        # Disabled by default (including public deployments). Opt in only on a
        # trusted local single-worker instance; no authentication is implied.
        if not enable_scan:
            raise HTTPException(403, "Scanning is disabled on this dashboard")
        if request.headers.get("X-ModelGuard-Action") != "scan":
            raise HTTPException(403, "Explicit scan header required")
        if request.url.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise HTTPException(403, "Scanning is restricted to local dashboard hosts")
        origin = request.headers.get("origin")
        if origin and (urlsplit(origin).netloc != request.url.netloc or urlsplit(origin).scheme != request.url.scheme):
            raise HTTPException(403, "Cross-origin scan denied")
        providers = list(dict.fromkeys(req.providers))
        if any(p not in lifecycle.PROVIDERS for p in providers):
            raise HTTPException(400, "Unknown provider")
        with lock:
            if scan_state["state"] == "running":
                raise HTTPException(409, "A scan is already running")
            scan_state.update(state="running", started_at=datetime.now(timezone.utc).isoformat(), finished_at=None, error=None, models=None, source_errors=None)

        def job():
            try:
                result = scanner(providers, {}, str(database), discover=True, probes=req.validate_sources)
                problems = sum(s["state"] != "PARSED" for s in result["sources"])
                with lock:
                    scan_state.update(state="partial" if problems else "completed", models=len(result["models"]), source_errors=problems)
            except Exception as exc:
                with lock:
                    scan_state.update(state="failed", error=str(exc)[:500])
            finally:
                with lock:
                    scan_state["finished_at"] = datetime.now(timezone.utc).isoformat()
        Thread(target=job, daemon=True).start()
        return {"state": "running"}

    if static:
        out = ROOT / "frontend" / "out"
        if (out / "index.html").is_file():
            app.mount("/", StaticFiles(directory=out, html=True), name="frontend")
        else:
            @app.get("/")
            def instructions():
                return {"message": "Build frontend: cd frontend && npm ci && npm run build; then restart the server."}
    return app


app = create_app()
