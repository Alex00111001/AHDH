"""Compare literal retrieval with a recorded semantic run on the same corpus."""

import argparse
from collections import Counter
import json
from math import log
from pathlib import Path
from time import perf_counter

from ahdh.semantic import words
from ahdh.repository import git


def literal_search(repo, revision, query):
    scores = Counter()
    for term in sorted(words(query)):
        result = git(repo, "grep", "-i", "-l", "-z", "-F", "-w", "-e", term,
                     revision, "--", ":(glob)django/**/*.py", check=False)
        if result.returncode not in (0, 1):
            raise RuntimeError(result.stderr.decode(errors="replace"))
        paths = [entry.decode().split(":", 1)[1] for entry in result.stdout.split(b"\0") if entry]
        weight = 1 / log(2 + len(paths))
        for path in paths:
            scores[path] += weight
    return sorted(scores, key=lambda path: (-scores[path], path))[:3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("semantic_report", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    revision = git(args.repo, "rev-parse", "HEAD").stdout.decode().strip()
    report = json.loads(args.semantic_report.read_text(encoding="utf-8"))
    cases = []
    for case in report["cases"]:
        if case["revision"] != revision:
            parser.error("The semantic report uses a different Git revision")
        start = perf_counter()
        paths = literal_search(args.repo, revision, case["query"])
        cases.append({
            "query": case["query"], "expected": case["expected"],
            "literal_results": paths, "literal_hit": case["expected"] in paths,
            "literal_seconds": round(perf_counter() - start, 3),
            "semantic_results": case["results"], "semantic_hit": case["expected"] in case["results"],
            "semantic_seconds_recorded": case["seconds"],
        })
    with args.output.open("x", encoding="utf-8") as file:
        json.dump({"revision": revision, "cases": cases,
                   "literal_hits_at_3": sum(c["literal_hit"] for c in cases),
                   "semantic_hits_at_3": sum(c["semantic_hit"] for c in cases)},
                  file, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
