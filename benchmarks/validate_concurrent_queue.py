"""Verify that two independent CLI supervisors serialize real MiMo tasks."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from ahdh.core import Journal
from ahdh.repository import git


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("Choose a new report path inside an existing directory")
    bundle = args.bundle.resolve(strict=True)
    product = Path(__file__).resolve().parents[1]
    with TemporaryDirectory(prefix="ahdh-fifo-") as directory:
        root = Path(directory)
        repo = root / "repo"
        git(root, "clone", "--quiet", str(bundle), str(repo))
        revision = git(repo, "rev-parse", "HEAD").stdout.decode().strip()
        cases = json.loads((repo / "cases.json").read_text(encoding="utf-8-sig"))
        case = next(case for case in cases if case["case"] == "GeneratedTestsCase")
        model = "mimo-v2.6:9b"
        manifest = root / "task.json"
        manifest.write_text(json.dumps({
            "version": 1, "repo": str(repo), "objective": case["objective"], "files": case["files"],
            "read_only": ["fulfilment/pricing.py"], "model": model,
            "verify": ["py.exe", "-3.12", "-B", "-m", "tests.check_cases", case["case"]],
        }), encoding="utf-8")
        jobs = run_jobs(product, manifest, [root / "first", root / "second"])
        first, second = sorted(jobs, key=lambda job: job["dispatched"])
        if not second["queued"] < first["finished"] <= second["dispatched"]:
            raise RuntimeError(f"Expected overlapping submissions and serialized execution: {jobs}")
        if (git(repo, "status", "--porcelain").stdout
                or git(repo, "rev-parse", "HEAD").stdout.decode().strip() != revision):
            raise RuntimeError("The evaluation repository changed")
    with args.output.open("x", encoding="utf-8") as file:
        json.dump({"revision": revision, "repo_clean": True, "separate_journals": True,
                   "model": model, "jobs": jobs}, file, indent=2)


def run_jobs(product, manifest, states):
    results = []
    workers = []
    try:
        for state in states:
            command = [sys.executable, "-X", "utf8", "-m", "ahdh", "--state-dir", str(state), "run", str(manifest)]
            worker = subprocess.Popen(command, cwd=product, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, text=True, encoding="utf-8")
            workers.append((state, worker))
        for state, worker in workers:
            stdout, stderr = worker.communicate(timeout=150)
            if worker.returncode:
                raise RuntimeError(f"Evaluation task failed: {stdout}\n{stderr}")
            result = json.loads(stdout)
            if result["status"] != "review":
                raise RuntimeError(f"Evaluation task did not reach review: {result}")
            events = Journal(state).timed_events(result["id"])
            stamps = {entry["event"]: stamp for entry, stamp in events}
            results.append({**result, "queued": stamps["queued"], "dispatched": stamps["dispatched"],
                            "finished": stamps["review"]})
    finally:
        for _, worker in workers:
            if worker.poll() is None:
                worker.terminate()
            worker.communicate(timeout=15)
    return results


if __name__ == "__main__":
    main()
