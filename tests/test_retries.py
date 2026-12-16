import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ahdh.core import Journal, Task, execute
from ahdh.repository import git
from ahdh.metrics import read_metrics


class RetryTests(unittest.TestCase):
    def test_empty_hybrid_proposal_retries_with_baseline_and_reuses_plan(self):
        for proposal in ([], [{"path": "rate.py", "content": "RATE = 10\n"}]):
            with self.subTest(proposal=proposal):
                self.check_empty_proposal_retry(proposal)

    def check_empty_proposal_retry(self, proposal):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            repo = home / "repo"
            repo.mkdir()
            git(repo, "init", "-q", "--template=")
            (repo / "rate.py").write_bytes(b"RATE = 10\n")
            git(repo, "add", "rate.py")
            git(repo, "-c", "user.name=Evaluation", "-c", "user.email=ahdh@example.invalid",
                "commit", "-qm", "Fixture")
            task = Task.from_data({
                "version": 1, "repo": str(repo), "objective": "Set RATE to 11",
                "files": ["rate.py"], "verify": ["verify.exe"], "planner": "codex-plus",
                "max_attempts": 2,
            }, home)
            journal = Journal(home / "state")
            with (patch("ahdh.core.plan", return_value=("Set RATE to 11", {})) as planner,
                  patch("ahdh.core.Ollama") as ollama,
                  patch("ahdh.core.verify", side_effect=[(1, "expected 11"), (0, "OK")])):
                editor = ollama.return_value
                editor.resident_vram.return_value = None
                editor.propose.side_effect = [
                    (proposal, {}),
                    ([{"path": "rate.py", "content": "RATE = 11\n"}], {}),
                ]
                run, status = execute(task, journal)
            self.assertEqual(status, "review")
            planner.assert_called_once()
            self.assertEqual(editor.propose.call_count, 2)
            first = editor.propose.call_args_list[0].kwargs["diagnostic"]
            self.assertEqual(first, {"exit_code": 1, "output": "Baseline verification output:\nexpected 11"})
            self.assertIn("expected 11", editor.propose.call_args.kwargs["diagnostic"]["output"])
            self.assertEqual([e["number"] for e in journal.events(run) if e["event"] == "retrying"], [2])
            self.assertIn("proposal_rejected", [e["event"] for e in journal.events(run)])
            self.assertEqual(git(repo, "status", "--porcelain").stdout, b"")
            self.assertEqual(read_metrics(journal, run)["context"], {
                "selected_bytes": 10, "editor_prepared_bytes": 20, "editor_repeated_bytes": 10,
            })
