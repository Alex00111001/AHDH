"""Measure local embedding retrieval against the fixed Django reference cases."""

import argparse
import json
from math import isfinite, sqrt
from pathlib import Path
from time import perf_counter

from ahdh.context_index import metadata_for
from ahdh.core import Ollama, local_endpoint
from ahdh.repository import git
from ahdh.scheduler import execution_slot
from ahdh.semantic import search_entries
from benchmarks.benchmark_semantico import CASES

BATCH_SIZE = 6


def unit_vector(values):
    if not values or any(type(value) not in (int, float) or not isfinite(value) for value in values):
        raise ValueError("Invalid embedding")
    norm = sqrt(sum(value * value for value in values))
    if not norm or not isfinite(norm):
        raise ValueError("Invalid embedding norm")
    return tuple(value / norm for value in values)


def embed(client, texts):
    data = client.request("/api/embed", {"model": client.model, "input": texts, "truncate": False})
    vectors = data["embeddings"]
    if len(vectors) != len(texts):
        raise ValueError("Ollama returned a different number of embeddings than requested")
    return [unit_vector(vector) for vector in vectors]


def rank(query, indexed):
    def score(entry):
        path, vector = entry
        return -sum(a * b for a, b in zip(query, vector, strict=True)), path

    return [path for path, _ in sorted(indexed, key=score)[:3]]


def measure(repo, revision, client):
    model = client.local_model(timeout=5)
    capabilities = client.request("/api/show", {"model": client.model}, timeout=5).get("capabilities")
    if isinstance(capabilities, list) and "embedding" not in capabilities:
        raise ValueError(f"Ollama does not advertise embedding support for {client.model}")
    begin = perf_counter()
    entries = search_entries(repo, revision, "django")
    records, _ = metadata_for(repo, entries)
    documents = [(path, "\n".join((path, entry["description"], " ".join(entry["symbols"]),
                                    entry["definition_docs"])))
                 for path, oid, _ in entries if (entry := records[oid]) is not None]
    indexed = []
    for offset in range(0, len(documents), BATCH_SIZE):
        batch = documents[offset:offset + BATCH_SIZE]
        vectors = embed(client, [text for _, text in batch])
        indexed.extend((path, vector) for (path, _), vector in zip(batch, vectors, strict=True))
    index_seconds = perf_counter() - begin
    cases = []
    for query, expected in CASES:
        started = perf_counter()
        instruction = "Retrieve the Python source file that implements the requested behavior."
        vector, = embed(client, [f"Instruct: {instruction}\nQuery: {query}"])
        paths = rank(vector, indexed)
        cases.append({"query": query, "expected": expected, "results": paths,
                      "hit_at_3": expected in paths, "query_seconds": perf_counter() - started})
    return {"revision": revision, "model": client.model, "model_digest": model.get("digest"),
            "indexed_files": len(indexed), "index_seconds": index_seconds,
            "hits_at_3": sum(case["hit_at_3"] for case in cases), "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--endpoint", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="qwen3-embedding:0.6b")
    args = parser.parse_args()
    if args.output.exists() or not args.output.parent.is_dir():
        parser.error("Choose a new report path inside an existing directory")
    repo = args.repo.resolve(strict=True)
    revision = git(repo, "rev-parse", "HEAD").stdout.decode().strip()
    try:
        client = Ollama(local_endpoint(args.endpoint), args.model)
        with execution_slot() as acquired:
            if not acquired:
                parser.error("AHDH is already running a task")
            report = measure(repo, revision, client)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
