import io
import json
import unittest
from unittest.mock import patch
import modelguard

class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self, *args):
        return json.dumps(self.payload).encode()

class ModelGuardTests(unittest.TestCase):
    @patch.dict("os.environ", {"OPENAI_API_KEY": "test"})
    @patch("modelguard.urlopen", return_value=FakeResponse({"data": [{"id": "gpt-demo"}]}))
    def test_listed_and_missing(self, mock_open):
        report, status = modelguard.inspect({"openai": ["gpt-demo", "old-demo"]})
        self.assertEqual(status, 1)
        self.assertEqual([x["status"] for x in report["results"]], ["LISTED", "NOT_LISTED"])

    @patch.dict("os.environ", {}, clear=True)
    def test_missing_credentials(self):
        report, status = modelguard.inspect({"openai": ["demo"]})
        self.assertEqual(status, 2)
        self.assertEqual(report["results"][0]["status"], "UNKNOWN")

    @patch.dict("os.environ", {"GOOGLE_API_KEY": "test"})
    @patch("modelguard.urlopen", return_value=FakeResponse({"models": [{"name": "models/gemini-demo"}]}))
    def test_google_prefix(self, mock_open):
        report, status = modelguard.inspect({"google": ["gemini-demo"]})
        self.assertEqual(status, 0)

if __name__ == "__main__":
    unittest.main()
