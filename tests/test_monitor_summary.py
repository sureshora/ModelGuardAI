from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import lifecycle
from scripts.monitor_summary import summarize, validate_database


class MonitorSummaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.db, self.report, self.csv = root / "public_models.db", root / "report.json", root / "report.csv"
        self.stamp = "2026-12-25T12:00:00+00:00"
        with closing(sqlite3.connect(self.db)) as con, con:
            lifecycle.schema(con)
            con.execute("INSERT INTO source_checks VALUES (?,?,?,?,?,?,?,?,?)",
                        (self.stamp, "openai", "https://developers.openai.com/api/docs/models/all",
                         None, "[]", "ERROR", "fixture", None, 0))
        self.report.write_text(json.dumps({"checked_at": self.stamp, "models": [],
                               "sources": [{"provider": "openai", "state": "ERROR"}]}))
        self.csv.write_text("provider,model\n")

    def test_partial_is_visible_even_with_zero_models(self):
        summary = summarize(self.db, self.report, self.csv, 2)
        self.assertIn("PARTIAL / UNVERIFIED", summary)
        self.assertIn("No sources were parsed", summary)
        self.assertIn("Source retrieval/errors: 1", summary)

    def test_missing_report_is_fatal(self):
        self.report.unlink()
        with self.assertRaises(OSError):
            summarize(self.db, self.report, self.csv, 2)

    def test_mismatched_batch_is_fatal(self):
        self.report.write_text(json.dumps({"checked_at": self.stamp, "models": [],
                               "sources": [{"provider": "openai", "state": "ERROR"}]*2}))
        with self.assertRaisesRegex(ValueError, "does not match"):
            summarize(self.db, self.report, self.csv, 2)

    def test_invalid_or_missing_database_is_fatal(self):
        with self.assertRaises(OSError):
            validate_database(self.db.with_name("absent.db"))
        invalid = self.db.with_name("invalid.db")
        with closing(sqlite3.connect(invalid)):
            pass
        with self.assertRaises(ValueError):
            validate_database(invalid)

    def test_unexpected_exit_code_is_fatal(self):
        with self.assertRaises(ValueError):
            summarize(self.db, self.report, self.csv, 9)


if __name__ == "__main__":
    unittest.main()
