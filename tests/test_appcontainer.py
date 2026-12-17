import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from ahdh.appcontainer import run, temporary_profile


class AppContainerTests(unittest.TestCase):
    def test_reads_process_output_and_denies_an_unshared_file(self):
        windows = Path(os.environ["SystemRoot"])
        system = windows / "System32"
        cmd = str(system / "cmd.exe")
        environment = {key: os.environ[key] for key in ("SystemRoot", "LOCALAPPDATA", "USERPROFILE")}
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "host-only.txt"
            target.write_bytes(b"synthetic benchmark input")
            host = subprocess.run([cmd, "/d", "/c", "type", str(target)], capture_output=True, check=True)
            self.assertIn(b"synthetic benchmark input", host.stdout)
            with temporary_profile() as (sid, _), tempfile.TemporaryFile() as output:
                status = run(sid, [cmd, "/d", "/c", "type", str(target)], system, environment, output)
                self.assertNotEqual(status, 0)
                output.seek(0)
                self.assertNotIn(b"synthetic benchmark input", output.read())
                status = run(sid, [cmd, "/d", "/c", "echo", "isolated-output"], system, environment, output)
                self.assertEqual(status, 0)
                output.seek(0)
                self.assertIn(b"isolated-output", output.read())
