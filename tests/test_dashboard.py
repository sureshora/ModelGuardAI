"""Offline API contract, evidence integrity and scan safety tests."""
from contextlib import closing
import tempfile
import time
import unittest
from pathlib import Path
import sqlite3
from unittest.mock import patch
try:
    from fastapi.testclient import TestClient
    from dashboard.server import create_app
except ImportError as exc:
    raise unittest.SkipTest("Dashboard dependencies not installed; pip install -r requirements-dashboard.txt") from exc
import lifecycle

def seed(path):
    with closing(sqlite3.connect(path)) as db, db:
        lifecycle.schema(db)
        db.executemany("INSERT INTO model_master VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",[
            ("openai","gpt-fixture","2026-12-25","2026-12-25","2026-12-25","DEPRECATED","https://developers.openai.com/api/docs/deprecations","Fixture evidence","2027-01-01","gpt-next","Synthetic test only","abc"),
            ("google","gemini-fixture","2026-12-25","2026-12-25","2026-12-25","DISCOVERED","https://aistudio.google.com/docs/models","Fixture listing",None,None,"Synthetic test only","xyz"),
            ("openai","gpt_underscore","2026-12-25","2026-12-25","2026-12-25","DISCOVERED",None,"=formula",None,None,"Synthetic test only","xyz")
        ])
        db.execute("INSERT INTO source_checks VALUES (?,?,?,?,?,?,?,?,?)",("2026-12-25","openai","https://developers.openai.com/api/docs/deprecations","https://developers.openai.com/api/docs/deprecations","[]","PARSED",None,"abc",1))
        db.execute("INSERT INTO source_checks VALUES (?,?,?,?,?,?,?,?,?)",("2026-12-26","openai","https://developers.openai.com/api/docs/deprecations",None,"[]","ERROR","offline",None,0))
        db.execute("INSERT INTO lifecycle_observations VALUES (?,?,?,?,?,?,?,?,?,?)",("2026-12-25","openai","gpt-fixture","DEPRECATED","https://developers.openai.com/api/docs/deprecations","Fixture evidence","2027-01-01","gpt-next","Synthetic test only","abc"))

class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"test.db"
        seed(self.path)
        self.client=TestClient(create_app(self.path,static=False,enable_scan=False))
    def tearDown(self):
        self.client.close()
        self.temp.cleanup()
    def test_summary_and_latest(self):
        data=self.client.get("/api/summary").json()
        self.assertEqual(data["models"],3)
        self.assertEqual(len(data["providers"]),21)
        self.assertEqual(data["counts"]["DEPRECATED"],1)
        self.assertEqual(data["source_counts"]["ERROR"],1)
        self.assertEqual(self.client.get("/api/sources").json()["items"][0]["state"],"ERROR")
        self.assertEqual(len(self.client.get("/api/history").json()["items"]),2)
    def test_filters_pagination_and_literal_search(self):
        r=self.client.get("/api/models?provider=openai&limit=1&page=2").json()
        self.assertEqual(r["count"],2)
        self.assertEqual(len(r["items"]),1)
        self.assertEqual(self.client.get("/api/models?q=_").json()["count"],1)
        self.assertEqual(self.client.get("/api/models?dated=true").json()["count"],1)
        self.assertEqual(self.client.get("/api/models?replacements=true").json()["count"],1)
        self.assertEqual(self.client.get("/api/models?provider=wrong").status_code,400)
        self.assertEqual(self.client.get("/api/models?limit=1000").status_code,422)
    def test_detail_observations(self):
        r=self.client.get("/api/model",params={"provider":"openai","model":"gpt-fixture"}).json()
        self.assertEqual(r["model"]["status"],"DEPRECATED")
        self.assertEqual(r["history"][0]["evidence"],"Fixture evidence")
        self.assertEqual(self.client.get("/api/model?provider=openai&model=missing").status_code,404)
    def test_exports(self):
        self.assertEqual(len(self.client.get("/api/export?format=json&dated=true").json()),1)
        csv=self.client.get("/api/export?format=csv")
        self.assertIn("attachment",csv.headers["content-disposition"])
        self.assertIn("'=formula",csv.text)
        self.assertEqual(self.client.get("/api/export?format=xml").status_code,400)
    def test_empty_database_not_created(self):
        path=Path(self.temp.name)/"absent.db"
        with TestClient(create_app(path,static=False)) as client:
            self.assertFalse(client.get("/api/health").json()["ready"])
            self.assertEqual(client.get("/api/summary").json()["models"],0)
        self.assertFalse(path.exists())
    def test_codespaces_preview_read_only(self):
        with patch.dict("os.environ", {"CODESPACES": "true"}):
            app = create_app(self.path, static=False, enable_scan=True)
        with TestClient(app, base_url="http://localhost") as client:
            health = client.get("/api/health").json()
            self.assertEqual(health["runtime"], "codespaces")
            self.assertFalse(health["scan_enabled"])
            response = client.post("/api/scan", json={"providers":["openai"]},
                                   headers={"X-ModelGuard-Action":"scan"})
            self.assertEqual(response.status_code, 403)
    def test_scan_disabled(self):
        r=self.client.post("/api/scan",json={"providers":["openai"]},headers={"X-ModelGuard-Action":"scan"})
        self.assertEqual(r.status_code,403)
    def test_controlled_local_scan(self):
        def fake(providers, registry, database, discover, probes):
            time.sleep(.1)
            return {"models":[{}],"sources":[{"state":"ERROR"}]}
        with TestClient(create_app(self.path,static=False,enable_scan=True,scanner=fake),base_url="http://localhost") as client:
            headers={"X-ModelGuard-Action":"scan","Origin":"http://localhost"}
            self.assertEqual(client.post("/api/scan",json={"providers":["openai"]}).status_code,403)
            self.assertEqual(client.post("/api/scan",json={"providers":["openai"]},headers={**headers,"Origin":"https://evil.test"}).status_code,403)
            self.assertEqual(client.post("/api/scan",json={"providers":["not-provider"]},headers=headers).status_code,400)
            self.assertEqual(client.post("/api/scan",json={"providers":["openai"]},headers=headers).status_code,202)
            self.assertEqual(client.post("/api/scan",json={"providers":["openai"]},headers=headers).status_code,409)
            for _ in range(30):
                r=client.get("/api/scan").json()
                if r["state"]!="running":break
                time.sleep(.02)
            self.assertEqual(r["state"],"partial")
            self.assertEqual(r["source_errors"],1)
        with TestClient(create_app(self.path,static=False,enable_scan=True,scanner=fake),base_url="https://public.example") as client:
            self.assertEqual(client.post("/api/scan",json={"providers":["openai"]},headers={"X-ModelGuard-Action":"scan"}).status_code,403)

if __name__=="__main__":
    unittest.main()
