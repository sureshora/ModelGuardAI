import unittest
from unittest.mock import patch
import tempfile
from pathlib import Path
import public_monitor as m

class PublicMonitorTests(unittest.TestCase):
    def test_exact_match(self):
        self.assertEqual(m.classify("model-a","Use model-a today")[0],"MENTIONED")
        self.assertEqual(m.classify("model-a","Use model-a-mini")[0],"UNVERIFIED")
    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            db = str(Path(d)/"history.db")
            with patch.object(m,"fetch",return_value="Use model-a"):
                self.assertFalse(m.monitor({"openai":["model-a"]},db)[0]["changed"])
            with patch.object(m,"fetch",return_value="No model"):
                row=m.monitor({"openai":["model-a"]},db)[0]
                self.assertTrue(row["changed"])
                self.assertEqual(row["status"],"UNVERIFIED")
    def test_failure(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(m,"fetch",side_effect=OSError("offline")):
                self.assertEqual(m.monitor({"openai":["model-a"]},str(Path(d)/"db"))[0]["status"],"UNVERIFIED")
