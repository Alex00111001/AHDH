"""Read-only readiness checks for AHDH."""

import platform
import shutil
import subprocess
import tempfile

from .codex_planner import account_status, codex_environment, executable
from .core import Ollama, local_endpoint


def check_environment(endpoint, model, check_codex=False):
    git = shutil.which("git.exe")
    report = {
        "python": {"ok": True, "version": platform.python_version()},
        "git": {"ok": bool(git), "executable": git},
    }
    try:
        client = Ollama(local_endpoint(endpoint), model)
        installed = client.local_model(timeout=3)
        report["ollama"] = {"ok": True, "model": model, "digest": installed.get("digest")}
    except (OSError, ValueError, TypeError, AttributeError) as error:
        report["ollama"] = {"ok": False, "model": model, "error": str(error)}
    if check_codex:
        try:
            with tempfile.TemporaryDirectory(prefix="ahdh-doctor-") as directory:
                report["codex"] = {"ok": True, **account_status(executable(), codex_environment(), directory)}
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
            report["codex"] = {"ok": False, "error": str(error)}
    return report
