import tempfile
import unittest
from pathlib import Path
import json

from ahdh.core import Journal
from ahdh.projects import Projects
from ahdh.repository import git


class ProjectsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        repo = self.root / "repo"
        repo.mkdir()
        git(repo, "init", "-q")
        git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "commit", "--allow-empty", "-qm", "Initial")
        self.registry = Projects(Journal(self.root / "state"))
        self.profile = {"name": "Demo", "repo": "repo", "verify": ["py.exe", "-3.12", "verify.py"]}

    def task(self, **fields):
        path = self.root / "task.json"
        path.write_text(json.dumps({"project": "demo", "version": 1, "objective": "Fix issue", **fields}),
                        encoding="utf-8")
        return self.registry.load_task(path)

    def test_persistent_profile_and_explicit_replacement(self):
        self.registry.save(self.profile, self.root)
        with self.assertRaisesRegex(ValueError, "ya existe"):
            self.registry.save({**self.profile, "name": "demo"}, self.root)
        self.registry = Projects(Journal(self.root / "state"))
        self.assertEqual(self.task().repo, (self.root / "repo").resolve())
        self.assertEqual(self.task().planner, "local")
        self.assertEqual(self.task().verify[-1], "verify.py")
        self.registry.save({**self.profile, "max_attempts": 3}, self.root, replace=True)
        self.assertEqual(self.task().max_attempts, 3)

    def test_cloud_requires_consent_and_task_cannot_override_profile(self):
        with self.assertRaisesRegex(ValueError, "allow_cloud"):
            self.registry.save({**self.profile, "planner": "codex-plus"}, self.root)
        self.registry.save(self.profile, self.root)
        with self.assertRaisesRegex(ValueError, "solo puede declarar"):
            self.task(planner="codex-plus")
        self.registry.save({**self.profile, "planner": "codex-plus", "allow_cloud": True},
                           self.root, replace=True)
        self.assertEqual(self.task().planner, "codex-plus")
