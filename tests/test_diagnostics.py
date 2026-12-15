import unittest
from unittest.mock import patch

from ahdh.diagnostics import check_environment


class DiagnosticTests(unittest.TestCase):
    def test_cloud_does_not_contact_ollama(self):
        with (patch("ahdh.diagnostics.Ollama") as ollama,
              patch("ahdh.diagnostics.executable"),
              patch("ahdh.diagnostics.account_status", return_value={"paid_credits": False}) as codex):
            report = check_environment("http://127.0.0.1:11434", "mimo", "cloud")
        ollama.assert_not_called()
        codex.assert_called_once()
        self.assertNotIn("ollama", report)
        self.assertTrue(report["codex"]["ok"])

    def test_local_does_not_contact_codex(self):
        with (patch("ahdh.diagnostics.Ollama") as ollama,
              patch("ahdh.diagnostics.account_status") as codex):
            ollama.return_value.local_model.return_value = {"digest": "example"}
            report = check_environment("http://127.0.0.1:11434", "mimo")
        codex.assert_not_called()
        self.assertNotIn("codex", report)
        self.assertEqual(report["ollama"]["digest"], "example")
