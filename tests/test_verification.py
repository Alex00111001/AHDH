import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ahdh.core import verify, verify_task
from ahdh.repository import git


class VerificationTests(unittest.TestCase):
    def test_verifier_process_does_not_inherit_model_credentials(self):
        variables = {
            "OPENAI_API_KEY": "synthetic",
            "AZURE_OPENAI_API_KEY": "synthetic",
            "CODEX_HOME": "synthetic",
            "CHATGPT_TOKEN": "synthetic",
            "OLLAMA_API_KEY": "synthetic",
            "AHDH_TEST_VALUE": "preserved",
        }
        env = SimpleNamespace(environ={**os.environ, **variables})
        with tempfile.TemporaryDirectory() as directory, patch("ahdh.core.os", env):
            code = (
                "import os; "
                f"assert not set({tuple(variables)[:-1]!r}).intersection(os.environ); "
                "assert os.environ['AHDH_TEST_VALUE'] == 'preserved'"
            )
            status, output = verify(Path(directory), [sys.executable, "-c", code])
        self.assertEqual(status, 0, output)

    def test_detects_workspace_change_before_next_verifier(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            git(repo, "init", "-q", "--template=")
            target = repo / "price.py"
            target.write_bytes(b"PRICE = 1\n")
            git(repo, "add", "price.py")
            git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "commit", "-qm", "Base")
            revision = git(repo, "rev-parse", "HEAD").stdout.decode().strip()
            task = SimpleNamespace(verify=("first.exe",), verify_additional=(("second.exe",),))

            def changed(checkout, command):
                (checkout / "price.py").write_bytes(b"PRICE = 2\n")
                return 0, "OK"

            with patch("ahdh.core.verify", side_effect=changed) as verifier:
                with self.assertRaisesRegex(ValueError, "control 1"):
                    verify_task(repo, task, lambda *args, **kwargs: None, 0, revision)
                verifier.assert_called_once_with(repo, ("first.exe",))

            target.write_bytes(b"PRICE = 1\n")

            target.write_bytes(b"PRICE = 2\n")
            candidate = git(repo, "diff", "--no-ext-diff", "--no-textconv", "--binary", revision).stdout

            def staged(checkout, command):
                git(checkout, "add", "price.py")
                return 0, "OK"

            with patch("ahdh.core.verify", side_effect=staged) as verifier:
                with self.assertRaisesRegex(ValueError, "ndice Git"):
                    verify_task(repo, task, lambda *args, **kwargs: None, 1, revision, candidate)
                verifier.assert_called_once_with(repo, ("first.exe",))
            git(repo, "restore", "--staged", "--", "price.py")
            target.write_bytes(b"PRICE = 1\n")

            def committed(checkout, command):
                git(checkout, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "commit", "--allow-empty", "-qm", "Unexpected revision")
                return 0, "OK"

            with patch("ahdh.core.verify", side_effect=committed) as verifier:
                with self.assertRaisesRegex(ValueError, "copia"):
                    verify_task(repo, task, lambda *args, **kwargs: None, 0, revision)
                verifier.assert_called_once_with(repo, ("first.exe",))
