"""Startup safeguards; no browser or external provider is used."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import launch


class LauncherTests(unittest.TestCase):
    def test_default_runtime_is_outside_synced_repository(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(launch.os.environ, {"FIN439_RUNTIME_DIR": directory}):
            folder = launch.runtime_path()
            self.assertEqual(folder.name, "venv")
            self.assertNotIn(launch.ROOT, folder.parents)

    def test_invalid_port_fails_before_runtime_creation(self):
        with patch.dict(launch.os.environ, {"FIN439_PORT": "not-a-port"}), \
             patch.object(launch, "ensure_runtime") as runtime:
            with self.assertRaisesRegex(RuntimeError, "FIN439_PORT"):
                launch.main()
            runtime.assert_not_called()

    def test_stalled_cached_runtime_is_rebuilt(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / "venv"
            (folder / "bin").mkdir(parents=True)
            (folder / "bin" / "python").touch()
            success = subprocess.CompletedProcess([], 0, "", "")
            with patch.object(launch, "runtime_path", return_value=folder), \
                 patch.object(launch, "run", return_value=success), \
                 patch.object(launch, "pins_match", return_value=True), \
                 patch.object(launch, "import_ready", side_effect=[False, True]), \
                 patch.object(launch, "quarantine") as quarantine, \
                 patch.object(launch, "create") as create, \
                 patch.object(launch, "install") as install:
                self.assertEqual(launch.ensure_runtime(), folder / "bin" / "python")
                quarantine.assert_called_once_with(folder)
                create.assert_called_once_with(folder)
                install.assert_called_once()

    def test_failed_server_never_prints_browser_url(self):
        with patch.object(launch.socket, "create_connection", side_effect=ConnectionRefusedError), \
             patch.object(launch.subprocess, "Popen") as popen, \
             patch("builtins.print") as printed:
            popen.return_value.poll.return_value = 2
            popen.return_value.returncode = 2
            with self.assertRaisesRegex(RuntimeError, "Uvicorn exited"):
                launch.serve(Path("/tmp/python"), 8765, [])
            self.assertFalse(any("Open http" in str(call) for call in printed.call_args_list))


if __name__ == "__main__":
    unittest.main()
