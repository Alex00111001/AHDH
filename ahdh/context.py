"""Resolve Python definitions and static imports at a committed Git revision."""

import ast
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import PurePosixPath
import re
import subprocess

from .repository import digest, git, validate_path

CONTEXT_BYTES = 16000
MAX_FILE_BYTES = 12000
MAX_EDITABLE = 8
MAX_CONTEXT_FILES = 32
IGNORED = {".venv", "venv", "node_modules", "dist", "build", "vendor", "__pycache__"}
SIMPLE_NAME = re.compile(r"\b[^\W\d]\w*\b", re.UNICODE)


@dataclass
class Context:
    files: dict[str, str]
    metadata: dict[str, dict]
    editable: tuple[str, ...]
    omitted: dict[str, str]


@dataclass(frozen=True)
class Module:
    names: tuple[str, ...]
    package: bool
    tree: ast.Module


def repository_files(repo, revision):
    listing = git(repo, "ls-tree", "-r", "-z", "--long", revision).stdout
    tracked = {}
    seen = set()
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        attributes, raw_name = entry.split(b"\t", 1)
        mode, kind, oid, size = attributes.split()
        if mode not in (b"100644", b"100755") or kind != b"blob":
            continue
        try:
            name = validate_path(raw_name.decode())
        except ValueError:
            continue
        key = name.casefold()
        if key in seen:
            raise ValueError(f"El árbol contiene rutas incompatibles con Windows: {name}")
        seen.add(key)
        tracked[name] = (oid, int(size))
    return tracked


def blob_batch(repo, entries):
    # Batch by object ID once per small block to bound the transient Git output.
    for offset in range(0, len(entries), 32):
        block = entries[offset:offset + 32]
        command = ["git", "-C", str(repo), "cat-file", "--batch"]
        output = subprocess.run(command, input=b"".join(oid + b"\n" for _, oid, _ in block),
                                capture_output=True, check=True, timeout=90).stdout
        cursor = 0
        for name, oid, size in block:
            end = output.index(b"\n", cursor)
            if output[cursor:end].split() != [oid, b"blob", str(size).encode()]:
                raise ValueError(f"Git devolvió un objeto inesperado: {name}")
            cursor = end + 1
            content = output[cursor:cursor + size]
            cursor += size
            if len(content) != size or output[cursor:cursor + 1] != b"\n":
                raise ValueError(f"Lectura incompleta del archivo: {name}")
            cursor += 1
            yield name, content


def module_names(name):
    parts = PurePosixPath(name).with_suffix("").parts
    package = parts[-1] == "__init__"
    parts = parts[:-1] if package else parts
    if not parts:
        return (), package
    options = [parts]
    if parts[0] == "src" and len(parts) > 1:
        options.insert(0, parts[1:])
    return tuple(".".join(option) for option in options), package


def definitions(nodes, prefix=""):
    for node in nodes:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            name = prefix + node.name
            yield name
            if isinstance(node, ast.ClassDef):
                yield from definitions(node.body, name + ".")
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    yield prefix + target.id


def python_index(contents):
    modules = {}
    by_module = defaultdict(set)
    by_symbol = defaultdict(set)
    for name, text in contents.items():
        if not name.endswith(".py"):
            continue
        try:
            tree = ast.parse(text, filename=name)
        except (SyntaxError, ValueError):
            continue
        names, package = module_names(name)
        modules[name] = Module(names, package, tree)
        for alias in names:
            by_module[alias].add(name)
        for definition in definitions(tree.body):
            by_symbol[definition.rsplit(".", 1)[-1]].add(name)
            by_symbol[definition].add(name)
            for alias in names:
                by_symbol[f"{alias}.{definition}"].add(name)
    return modules, by_module, by_symbol


def imports(module):
    for node in ast.walk(module.tree):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                prefixes = []
                for alias in module.names:
                    parts = alias.split(".")
                    package = parts if module.package else parts[:-1]
                    if len(package) >= node.level:
                        prefixes.append(".".join(package[:len(package) - node.level + 1]))
            else:
                prefixes = [""]
            for prefix in prefixes:
                base = ".".join(part for part in (prefix, node.module) if part)
                if base:
                    yield base
                    yield from (f"{base}.{item.name}" for item in node.names if item.name != "*")


def select_context(repo, revision, explicit, symbols, objective):
    tracked = repository_files(repo, revision)
    for name in explicit:
        if name not in tracked or tracked[name][1] > MAX_FILE_BYTES:
            raise ValueError(f"Archivo explícito no disponible o demasiado grande: {name}")
    entries = [(name, *meta) for name, meta in tracked.items()
               if name in explicit or (name.endswith(".py") and meta[1] <= MAX_FILE_BYTES
               and not IGNORED.intersection(part.casefold() for part in PurePosixPath(name).parts[:-1]))]
    contents = {}
    for name, raw in blob_batch(repo, entries):
        try:
            if b"\0" in raw:
                raise ValueError("archivo binario")
            contents[name] = raw.decode("utf-8")
        except ValueError:
            if name in explicit:
                raise ValueError(f"Archivo explícito fuera del contexto de texto UTF-8: {name}") from None
    modules, by_module, by_symbol = python_index(contents)
    requested = symbols or (() if explicit else tuple(dict.fromkeys(
        token for token in SIMPLE_NAME.findall(objective) if token in by_symbol)))
    reasons = {name: ["explicit"] for name in explicit}
    roots = list(explicit)
    for symbol in requested:
        candidates = sorted(by_symbol.get(symbol, ()))
        if not candidates:
            raise ValueError(f"Símbolo no encontrado en los archivos Python indexados: {symbol}")
        if len(candidates) > 1:
            scoped = [name for name in candidates if name in explicit]
            if len(scoped) == 1:
                candidates = scoped
            else:
                sample = ", ".join(candidates[:8])
                raise ValueError(f"Símbolo ambiguo: {symbol} ({sample}). Usa un nombre cualificado.")
        name = candidates[0]
        if name not in reasons:
            roots.append(name)
        reasons.setdefault(name, []).append(f"symbol:{symbol}")
    if not roots:
        raise ValueError("No se encontraron símbolos en el objetivo. Indica symbols o files.")
    editable = explicit or tuple(roots)
    if len(editable) > MAX_EDITABLE:
        raise ValueError("Demasiados archivos editables. Acota los símbolos de la tarea.")

    files = {}
    metadata = {}
    omitted = {}
    budget = CONTEXT_BYTES
    pending = deque(roots)
    visited = set(roots)
    while pending:
        name = pending.popleft()
        text = contents[name]
        data = text.encode("utf-8")
        if len(data) > budget or len(files) >= MAX_CONTEXT_FILES:
            if name in roots:
                raise ValueError("Los archivos raíz exceden el presupuesto de contexto.")
            omitted[name] = "budget"
            continue
        files[name] = text
        metadata[name] = {"sha256": digest(data), "bytes": len(data),
                          "editable": name in editable, "reasons": reasons[name]}
        budget -= len(data)
        if name not in modules:
            continue
        targets = {target for imported in imports(modules[name])
                   for target in by_module.get(imported, ()) if target != name}
        for target in sorted(targets):
            reasons.setdefault(target, []).append(f"import:{name}")
            if target not in visited:
                pending.append(target)
                visited.add(target)
    return Context(files, metadata, editable, omitted)

