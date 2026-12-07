import os
from pathlib import Path
import subprocess
import sys


PROJECT_DIR = Path(__file__).resolve().parent
APP_PATH = PROJECT_DIR / "app.py"
VENV_PYTHON = PROJECT_DIR / ".venv" / (
    "Scripts/python.exe" if os.name == "nt" else "bin/python"
)

if VENV_PYTHON.is_file() and Path(sys.executable).resolve() != VENV_PYTHON.resolve():
    subprocess.run(
        [str(VENV_PYTHON), str(Path(__file__).resolve())],
        cwd=PROJECT_DIR,
        check=True,
    )
    raise SystemExit(0)

if sys.version_info[:2] != (3, 14):
    raise SystemExit(
        "This project requires Python 3.14. Set up its environment with: "
        "py -3.14 -m venv .venv"
    )

subprocess.run(
    [sys.executable, "-m", "streamlit", "run", str(APP_PATH)],
    cwd=PROJECT_DIR,
    check=True,
)
