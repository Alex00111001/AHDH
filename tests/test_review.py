import tempfile
import unittest
from pathlib import Path

from ahdh.core import Journal
from ahdh.repository import digest, git
from ahdh.review import ReviewError, apply_review


class ReviewTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        home = Path(directory.name)
        self.repo = home / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "--template=")
        git(self.repo, "config", "core.autocrlf", "false")
        self.target = self.repo / "price.py"
        self.target.write_bytes(b"PRICE = 1\n")
        git(self.repo, "add", "price.py")
        self.commit("Base")
        self.revision = git(self.repo, "rev-parse", "HEAD").stdout.decode().strip()
        self.target.write_bytes(b"PRICE = 2\n")
        patch = git(self.repo, "diff", "--no-ext-diff", "--no-textconv").stdout
        self.target.write_bytes(b"PRICE = 1\n")
        self.journal = Journal(home / "state")
        self.run_id = "a" * 32
        self.fingerprint = digest(patch)
        artifacts = self.journal.root / "artifacts"
        artifacts.mkdir()
        self.artifact = artifacts / f"{self.run_id}.patch"
        self.artifact.write_bytes(patch)
        for event, details in (
            ("started", {"repo": str(self.repo), "revision": self.revision}),
            ("context", {"editable": ["price.py"]}),
            ("patch", {"sha256": self.fingerprint}),
            ("verified", {"exit_code": 0}),
            ("review", {}),
        ):
            self.journal.record(self.run_id, event, **details)

    def commit(self, message):
        git(self.repo, "-c", "user.name=Evaluation", "-c", "user.email=ahdh@example.invalid",
            "commit", "--allow-empty", "-qm", message)

    def test_requires_matching_approval_and_applies_only_once(self):
        with self.assertRaises(ReviewError):
            apply_review(self.journal, self.run_id, "0" * 64)
        self.assertEqual(self.target.read_bytes(), b"PRICE = 1\n")
        self.assertEqual(apply_review(self.journal, self.run_id, self.fingerprint), ["price.py"])
        self.assertEqual(self.target.read_bytes(), b"PRICE = 2\n")
        self.assertEqual(git(self.repo, "diff", "--cached", "--name-only").stdout, b"")
        with self.assertRaises(ReviewError):
            apply_review(self.journal, self.run_id, self.fingerprint)

    def test_rejects_artifact_altered_after_verification(self):
        self.artifact.write_bytes(self.artifact.read_bytes() + b"\n")
        with self.assertRaises(ReviewError):
            apply_review(self.journal, self.run_id, self.fingerprint)
        self.assertEqual(self.target.read_bytes(), b"PRICE = 1\n")

    def test_rejects_changed_git_revision(self):
        self.commit("New revision")
        with self.assertRaises(ReviewError):
            apply_review(self.journal, self.run_id, self.fingerprint)
        self.assertEqual(self.target.read_bytes(), b"PRICE = 1\n")
        self.assertEqual(git(self.repo, "status", "--porcelain").stdout, b"")

    def test_preserves_local_work_in_an_affected_file(self):
        self.target.write_bytes(b"PRICE = 3\n")
        with self.assertRaises(ReviewError):
            apply_review(self.journal, self.run_id, self.fingerprint)
        self.assertEqual(self.target.read_bytes(), b"PRICE = 3\n")

    def test_preserves_staged_work_in_an_affected_file(self):
        self.target.write_bytes(b"PRICE = 3\n")
        git(self.repo, "add", "price.py")
        self.target.write_bytes(b"PRICE = 1\n")
        with self.assertRaisesRegex(ReviewError, "cambios preparados"):
            apply_review(self.journal, self.run_id, self.fingerprint)
        self.assertEqual(self.target.read_bytes(), b"PRICE = 1\n")
        self.assertEqual(git(self.repo, "show", ":price.py").stdout, b"PRICE = 3\n")

    def test_rejects_patch_outside_reviewed_scope(self):
        self.journal.record(self.run_id, "context", editable=["other.py"])
        with self.assertRaisesRegex(ReviewError, "fuera del alcance"):
            apply_review(self.journal, self.run_id, self.fingerprint)
        self.assertEqual(git(self.repo, "status", "--porcelain").stdout, b"")
        self.assertFalse(any(row["event"] == "approved" for row in self.journal.events(self.run_id)))
