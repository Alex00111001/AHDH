import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from ahdh.core import verify_task
from ahdh.repository import git


class VerificationTests(unittest.TestCase):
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

            def committed(checkout, command):
                git(checkout, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "commit", "--allow-empty", "-qm", "Unexpected revision")
                return 0, "OK"

            with patch("ahdh.core.verify", side_effect=committed) as verifier:
                with self.assertRaisesRegex(ValueError, "copia"):
                    verify_task(repo, task, lambda *args, **kwargs: None, 0, revision)
                verifier.assert_called_once_with(repo, ("first.exe",))
