"""Read immutable Git revisions and validate project paths."""

import hashlib
from pathlib import Path, PurePosixPath
import re
import subprocess

FILE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._ -]*")
SECRET_NAME = re.compile(r"(^|[._-])(secret[s]?|credential[s]?|token[s]?|id_rsa)([._-]|$)", re.I)


def git_command(cwd, *args, preserve_eol=False):
    hooks = Path(__file__).parent / "disabled-git-hooks"
    command = ["git", "-c", f"core.hooksPath={hooks}"]
    if not preserve_eol:
        command.extend(("-c", "core.autocrlf=false"))
    return [*command, "-C", str(cwd), *args]


def git(cwd, *args, check=True, input_data=None, preserve_eol=False):
    return subprocess.run(
        git_command(cwd, *args, preserve_eol=preserve_eol),
        input=input_data, capture_output=True, check=check, timeout=90,
    )


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate_path(name):
    path = PurePosixPath(name)
    if (path.as_posix() != name or not path.parts or
            any(not FILE_NAME.fullmatch(part) or part.endswith((".", " "))
                or Path(part).is_reserved() or SECRET_NAME.search(part)
                for part in path.parts) or
            path.suffix.casefold() in {".pem", ".key", ".pfx", ".p12"}):
        raise ValueError(f"Ruta fuera del alcance permitido: {name}")
    return name
