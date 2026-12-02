"""Portable MP2 bootstrap: python setup_mp2.py [--check | --no-run]."""

import argparse
import subprocess
import sys
import venv
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ENVIRONMENT = ROOT / ".venv-mp2"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Set up and run the Mini Project 2 scaffold")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="Check the scaffold and exit")
    action.add_argument("--no-run", action="store_true", help="Install dependencies without starting")
    parser.add_argument("--skip-install", action="store_true", help="Reuse already installed dependencies")
    args = parser.parse_args(argv)
    if sys.version_info < (3, 11):
        parser.error("Python 3.11 or newer is required.")

    python = ENVIRONMENT / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if not python.exists():
        venv.EnvBuilder(with_pip=True).create(ENVIRONMENT)
    if not args.skip_install:
        subprocess.run(
            [str(python), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")],
            cwd=ROOT, check=True,
        )
    print("Environment ready. MP2 security features remain planned; see docs/mp2/README.md.", flush=True)
    if args.no_run:
        return 0
    command = [str(python), "-m", "mp2"]
    if args.check:
        command.append("--check")
    process = subprocess.Popen(command, cwd=ROOT)
    try:
        return process.wait()
    except KeyboardInterrupt:
        # Console Ctrl+C is also delivered to the managed child. Bound teardown
        # and include descendants when Windows uses a virtual-environment launcher.
        if process.poll() is None:
            if sys.platform == "win32":
                try:
                    subprocess.run(
                        ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                        capture_output=True, timeout=10, check=False,
                    )
                except (OSError, subprocess.TimeoutExpired):
                    pass  # Continue to the owned-process wait/kill fallback.
                if process.poll() is None:
                    process.terminate()
            else:
                process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
