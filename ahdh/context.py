"""Resolve Python definitions and static imports at a committed Git revision."""

from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import PurePosixPath
import re
import time

from .context_index import metadata_for
from .repository import blob_batch, digest, git, validate_path

CONTEXT_BYTES = 16000
MAX_FILE_BYTES = 12000
MAX_ANALYSIS_BYTES = 256 * 1024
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
    index_stats: dict[str, int]


@dataclass(frozen=True)
class Module:
    names: tuple[str, ...]
    package: bool
    imports: list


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


def python_index(entries, analysis):
    modules = {}
    by_module = defaultdict(set)
    by_symbol = defaultdict(set)
    for name, oid, _ in entries:
        entry = analysis[oid]
        if entry is None:
            continue
        names, package = module_names(name)
        modules[name] = Module(names, package, entry["imports"])
        for alias in names:
            by_module[alias].add(name)
        for definition in entry["symbols"]:
            by_symbol[definition.rsplit(".", 1)[-1]].add(name)
            by_symbol[definition].add(name)
            for alias in names:
                by_symbol[f"{alias}.{definition}"].add(name)
    return modules, by_module, by_symbol


def imports(module):
    for level, imported, names in module.imports:
        if level:
            prefixes = []
            for alias in module.names:
                parts = alias.split(".")
                package = parts if module.package else parts[:-1]
                if len(package) >= level:
                    prefixes.append(".".join(package[:len(package) - level + 1]))
        else:
            prefixes = [""]
        for prefix in prefixes:
            base = ".".join(part for part in (prefix, imported) if part)
            if base:
                yield base
                yield from (f"{base}.{item}" for item in names if item != "*")


def select_context(repo, revision, explicit, symbols, objective, database=None):
    clock = time.perf_counter_ns()
    tracked = repository_files(repo, revision)
    for name in explicit:
        if name not in tracked or tracked[name][1] > MAX_FILE_BYTES:
            raise ValueError(f"Archivo explícito no disponible o demasiado grande: {name}")
    entries = [(name, *meta) for name, meta in tracked.items()
               if name.endswith(".py") and meta[1] <= MAX_ANALYSIS_BYTES and (
                   name in explicit or not IGNORED.intersection(
                       part.casefold() for part in PurePosixPath(name).parts[:-1]))]
    analysis, index_stats = metadata_for(repo, entries, database)
    modules, by_module, by_symbol = python_index(entries, analysis)
    index_stats["elapsed_ns"] = time.perf_counter_ns() - clock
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

    selected = []
    omitted = {}
    budget = CONTEXT_BYTES
    pending = deque(roots)
    visited = set(roots)
    while pending:
        name = pending.popleft()
        oid, size = tracked[name]
        if size > MAX_FILE_BYTES:
            if name in roots:
                raise ValueError(f"El archivo raíz {name} excede el límite de edición por archivo.")
            omitted[name] = "file_size"
            continue
        if size > budget or len(selected) >= MAX_CONTEXT_FILES:
            if name in roots:
                raise ValueError("Los archivos raíz exceden el presupuesto de contexto.")
            omitted[name] = "budget"
            continue
        selected.append((name, oid, size))
        budget -= size
        if name not in modules:
            continue
        targets = {target for imported in imports(modules[name])
                   for target in by_module.get(imported, ()) if target != name}
        for target in sorted(targets):
            reasons.setdefault(target, []).append(f"import:{name}")
            if target not in visited:
                pending.append(target)
                visited.add(target)
    files = {}
    metadata = {}
    for name, data in blob_batch(repo, selected):
        try:
            if b"\0" in data:
                raise ValueError("archivo binario")
            files[name] = data.decode("utf-8")
        except ValueError:
            raise ValueError(f"Archivo explícito fuera del contexto de texto UTF-8: {name}") from None
        metadata[name] = {"sha256": digest(data), "bytes": len(data),
                          "editable": name in editable, "reasons": reasons[name]}
    index_stats["context_files_read"] = len(files)
    return Context(files, metadata, editable, omitted, index_stats)
