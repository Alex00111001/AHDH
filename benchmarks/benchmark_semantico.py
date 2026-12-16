"""Measure semantic retrieval against known Django references."""

import argparse
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from time import perf_counter

from ahdh.repository import git
from benchmarks.benchmark_contexto_literal import literal_search
from ahdh.semantic import semantic_search

CASES = (
    ("Convert a duration to an ISO 8601 representation", "django/utils/duration.py"),
    ("Lee una fecha y hora con zona horaria desde una cadena", "django/utils/dateparse.py"),
    ("Marca texto HTML como seguro para evitar el escape automático", "django/utils/safestring.py"),
    ("Administra conexiones persistentes con distintos motores de base de datos", "django/db/utils.py"),
    ("Does an uploaded file stay in memory or spill onto disk?", "django/core/files/uploadhandler.py"),
    ("Resuelve una ruta web a la vista correspondiente", "django/urls/resolvers.py"),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--endpoint", default="http://127.0.0.1:11434")
    parser.add_argument("--literal", action="store_true", help="Measure the literal baseline in the same run")
    parser.add_argument("--model", default="mimo-v2.6:9b")
    parser.add_argument("--no-expansion", action="store_true", help="Rank candidates without model-generated search terms")
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    revision = git(repo, "rev-parse", "HEAD").stdout.decode().strip()
    with TemporaryDirectory(prefix="ahdh-semantic-index-") as directory:
        cases = evaluate(args, repo, revision, Path(directory) / "index.sqlite")
    with args.output.open("x", encoding="utf-8") as file:
        json.dump({"revision": revision, "model": args.model, "expand_query": not args.no_expansion, "cases": cases,
                   "hits_at_3": sum(case["rank"] is not None for case in cases)},
                  file, ensure_ascii=False, indent=2)


def evaluate(args, repo, revision, database):
    cases = []
    for query, expected in CASES:
        git(repo, "cat-file", "-e", f"{revision}:{expected}")
        baseline = {}
        if args.literal:
            start = perf_counter()
            paths = literal_search(repo, revision, query)
            baseline = {"literal": {"results": paths, "hit_at_3": expected in paths,
                                    "seconds": round(perf_counter() - start, 3)}}
        start = perf_counter()
        result = semantic_search(repo, query, "django", args.endpoint, args.model, 3, revision=revision,
                                 database=database, expand_query=not args.no_expansion)
        rank = next((index for index, name in enumerate(result["results"], 1) if name == expected), None)
        cases.append({
            "query": query, "expected": expected, "rank": rank,
            "seconds": round(perf_counter() - start, 3), **result, **baseline,
            "shortlist_hit_at_3": expected in result["catalog"][:3],
        })
    return cases


if __name__ == "__main__":
    main()
