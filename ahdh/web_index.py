"""Optional index of JavaScript and TypeScript declarations and relative imports."""

import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import shutil
import subprocess

from .repository import blob_batch

EXTENSIONS = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx")


def relative_imports(name, imports, tracked):
    directory = posixpath.dirname(name)
    for specifier in imports:
        if not specifier.startswith(("./", "../")):
            continue
        base = posixpath.normpath(posixpath.join(directory, specifier))
        stem, suffix = posixpath.splitext(base)
        paths = [base]
        if suffix in (".js", ".mjs", ".cjs", ".jsx"):
            paths.extend(stem + extension for extension in (".ts", ".mts", ".cts", ".tsx"))
        elif not suffix:
            paths.extend(base + extension for extension in EXTENSIONS)
            paths.extend(base + "/index" + extension for extension in EXTENSIONS)
        match = next((path for path in paths if path in tracked and path.endswith(EXTENSIONS)), None)
        if match:
            yield match


def web_modules(repo, tracked, max_bytes, ignored):
    setting = os.environ.get("AHDH_TYPESCRIPT")
    if not setting:
        return
    compiler = Path(setting)
    node = shutil.which("node.exe")
    if not node or not compiler.is_absolute() or not compiler.is_file():
        raise ValueError("AHDH_TYPESCRIPT requiere Node y la ruta absoluta a un compilador TypeScript instalado.")
    script = Path(__file__).with_name("analyze_web_sources.cjs")
    entries = [(name, *meta) for name, meta in tracked.items()
               if name.endswith(EXTENSIONS) and meta[1] <= max_bytes
               and not ignored.intersection(part.casefold() for part in PurePosixPath(name).parts[:-1])]
    for offset in range(0, len(entries), 128):
        documents = []
        for name, raw in blob_batch(repo, entries[offset:offset + 128]):
            try:
                source = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                continue
            documents.append({"name": name, "source": source})
        completed = subprocess.run(
            [node, str(script), str(compiler)], cwd=script.parent,
            input=json.dumps(documents, ensure_ascii=False).encode("utf-8"),
            capture_output=True, check=True, timeout=60, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        for row in json.loads(completed.stdout)["files"]:
            if not row["syntaxErrors"]:
                name = row["name"]
                yield name, row, tuple(relative_imports(name, row["imports"], tracked))
