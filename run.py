"""One-command launcher for AbidRecon.

Run ``python run.py`` — if Flask, requests or fpdf2 is missing, they are
installed from requirements.txt automatically, then the app starts.
"""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIRED = {
    "flask": "Flask",
    "requests": "requests",
    "fpdf": "fpdf2",
}


def missing_packages():
    return [
        package
        for module, package in REQUIRED.items()
        if importlib.util.find_spec(module) is None
    ]


def ensure_dependencies():
    missing = missing_packages()
    if not missing:
        return
    print("Installing required packages: " + ", ".join(missing))
    requirement_file = ROOT / "requirements.txt"
    command = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--disable-pip-version-check",
        "-r",
        str(requirement_file),
    ]
    try:
        subprocess.check_call(command, cwd=str(ROOT))
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(
            "Could not install dependencies automatically.\n"
            "Run this manually, then try again:\n"
            f"  {sys.executable} -m pip install -r requirements.txt\n"
            f"Details: {exc}"
        )


def main():
    ensure_dependencies()
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from app import SETTINGS, app

    print(f"AbidRecon running at http://{SETTINGS.host}:{SETTINGS.port}")
    app.run(
        host=SETTINGS.host,
        port=SETTINGS.port,
        threaded=True,
        debug=SETTINGS.debug,
        use_reloader=False,
    )


if __name__ == "__main__":
    main()
