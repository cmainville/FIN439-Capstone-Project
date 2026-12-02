"""Local FastAPI launcher with a non-iCloud runtime and verified readiness."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
STARTUP_SECONDS = 45
INSTALL_SECONDS = 300


def fail(message: str) -> None:
    raise RuntimeError(message)


def run(command: list[str], *, timeout: int, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        fail(f"Timed out after {timeout}s: {Path(command[0]).name} {command[1] if len(command) > 1 else ''}. ")
    except OSError as exc:
        fail(f"Could not start {Path(command[0]).name}: {type(exc).__name__}.")


def runtime_path() -> Path:
    override = os.environ.get("FIN439_RUNTIME_DIR")
    if override:
        base = Path(override).expanduser().resolve()
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches" / "FIN43900-Investment-Workbench"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "fin439-investment-workbench"
    if base == ROOT or ROOT in base.parents:
        fail("Runtime directory must be outside the synced project folder. Set FIN439_RUNTIME_DIR to a local path.")
    identity = hashlib.sha256(str(ROOT).encode()).hexdigest()[:12]
    return base / identity / "venv"


def python_in(folder: Path) -> Path:
    return folder / "bin" / "python"


def quarantine(folder: Path) -> None:
    backup = folder.with_name(f"venv-stalled-{time.time_ns()}")
    print(f"Existing isolated runtime failed its import check; preserving it as {backup.name} and rebuilding.", flush=True)
    folder.rename(backup)


def create(folder: Path) -> None:
    result = run([sys.executable, "-m", "venv", str(folder)], timeout=60)
    if result.returncode != 0:
        fail("Could not create an isolated Python environment outside iCloud. Check disk space and directory permissions.")


def pins_match(python: Path) -> bool:
    code = ("from importlib.metadata import version; from pathlib import Path; "
            "req=[line.strip().split('==',1) for line in Path('requirements.txt').read_text().splitlines() "
            "if '==' in line]; assert all(version(name)==pinned for name,pinned in req)")
    result = run([str(python), "-c", code], timeout=12)
    return result.returncode == 0


def import_ready(python: Path) -> bool:
    result = run([str(python), "-c", "import webapp.server"], timeout=20)
    return result.returncode == 0


def install(python: Path) -> None:
    print("Installing pinned dependencies into the isolated local runtime…", flush=True)
    result = run([str(python), "-m", "pip", "install", "--disable-pip-version-check",
                  "-r", "requirements.txt"], timeout=INSTALL_SECONDS)
    if result.returncode != 0:
        detail = "Network or package-index access may be unavailable." if any(
            word in result.stderr.lower() for word in ("connection", "dns", "resolve", "network")) else "Check Python 3.14 and requirements.txt."
        fail(f"Dependency installation failed in the isolated runtime. {detail} No existing project data was changed.")


def ensure_runtime() -> Path:
    folder = runtime_path()
    try:
        folder.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    except OSError:
        fail(f"Cannot write the isolated runtime at {folder.parent}. Set FIN439_RUNTIME_DIR to a writable local directory outside iCloud.")
    python = python_in(folder)
    had_runtime = folder.exists()
    if had_runtime:
        try:
            version = run([str(python), "-c", "import sys; assert sys.version_info[:2] == (3, 14)"], timeout=5) if python.exists() else None
        except RuntimeError:
            version = None
        if version is None or version.returncode != 0:
            quarantine(folder)
            had_runtime = False
    if not had_runtime:
        print(f"Creating isolated Python runtime outside iCloud: {folder.parent}", flush=True)
        create(folder)
    python = python_in(folder)
    try:
        dependencies_ok = pins_match(python) and run([str(python), "-m", "pip", "check"], timeout=20).returncode == 0
    except RuntimeError:
        dependencies_ok = False
        if had_runtime:
            quarantine(folder)
            create(folder)
            python = python_in(folder)
            had_runtime = False
    if not dependencies_ok:
        install(python)
    try:
        ready = import_ready(python)
    except RuntimeError:
        ready = False
    if not ready:
        if had_runtime:
            quarantine(folder)
            create(folder)
            python = python_in(folder)
            install(python)
            if not import_ready(python):
                fail("Application import failed after rebuilding the isolated runtime. Check installed dependencies and Python 3.14.")
        else:
            fail("Application import failed in the new isolated runtime. Check installed dependencies and Python 3.14.")
    return python


def ready(url: str, *, demo: bool) -> bool:
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=2) as response:
            if response.status != 200:
                return False
            body = json.load(response)
        return bool(body.get("portfolio")) if demo else body.get("status") == "ready"
    except (OSError, ValueError, urllib.error.URLError):
        return False


def serve(python: Path, port: int, extra: list[str]) -> int:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.25):
            fail(f"Port {port} is already in use. Set FIN439_PORT to another free port and rerun ./run.sh.")
    except (ConnectionRefusedError, TimeoutError, PermissionError, OSError):
        pass
    command = [str(python), "-m", "uvicorn", "webapp.server:app", "--host", "127.0.0.1",
               "--port", str(port), "--no-access-log", *extra]
    child = subprocess.Popen(command, cwd=ROOT)
    def stop(_signum, _frame):
        raise KeyboardInterrupt
    previous = signal.signal(signal.SIGTERM, stop)
    base = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + STARTUP_SECONDS
    try:
        while time.monotonic() < deadline:
            if child.poll() is not None:
                fail(f"Uvicorn exited with status {child.returncode}. Check the startup error above; if the port is occupied, set FIN439_PORT to a free port.")
            if ready(base + "/api/health", demo=False) and ready(base + "/api/demo", demo=True):
                print(f"Ready: {base}/api/health and {base}/api/demo returned HTTP 200.", flush=True)
                print(f"Open {base} in your browser. Press Ctrl+C to stop.", flush=True)
                return child.wait()
            time.sleep(0.25)
        fail(f"Startup exceeded {STARTUP_SECONDS}s before health and Demo were ready. Check server output above and retry.")
    except KeyboardInterrupt:
        print("Stopping local server…", flush=True)
        return 0
    finally:
        signal.signal(signal.SIGTERM, previous)
        if child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:
                child.wait(timeout=8)
            except subprocess.TimeoutExpired:
                child.terminate()
                child.wait(timeout=5)


def main() -> int:
    if sys.version_info[:2] != (3, 14):
        fail("Python 3.14 is required by the pinned dependencies.")
    raw_port = os.environ.get("FIN439_PORT", "8765")
    try:
        port = int(raw_port)
    except ValueError:
        fail("FIN439_PORT must be an integer between 1 and 65535.")
    if not 1 <= port <= 65535:
        fail("FIN439_PORT must be between 1 and 65535.")
    python = ensure_runtime()
    return serve(python, port, sys.argv[1:])


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(f"Startup failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except OSError as exc:
        print(f"Startup failed: {type(exc).__name__} while preparing the isolated runtime. Check local cache permissions and disk space.", file=sys.stderr)
        raise SystemExit(1)
