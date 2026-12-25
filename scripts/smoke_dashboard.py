"""Offline smoke test: production export and FastAPI run on one origin."""
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from dashboard.server import create_app


def main():
    with TemporaryDirectory() as tmp:
        with TestClient(create_app(Path(tmp) / "absent.db", enable_scan=False)) as client:
            home = client.get("/")
            assert home.status_code == 200, home.status_code
            assert "text/html" in home.headers["content-type"]
            assert "ModelGuardAI" in home.text
            health = client.get("/api/health")
            assert health.status_code == 200
            assert health.json()["ready"] is False
            assert health.json()["scan_enabled"] is False
            assert client.get("/api/summary").json()["models"] == 0
            assert len(client.get("/api/summary").json()["providers"]) == 21
    print("Production frontend + API smoke test passed.")


if __name__ == "__main__":
    main()
