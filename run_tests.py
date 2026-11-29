"""Portable test runner — works from any checkout location, any OS.

Previously this script hardcoded C:/VidBrief paths, so the test suite could
only run on the original author's machine at that exact location. Paths are
now derived from this file's location.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"

# Prefer the project virtualenv if one exists (Windows or POSIX layout).
for venv_site in (
    ROOT / ".venv" / "Lib" / "site-packages",          # Windows venv
    ROOT / ".venv" / "lib",                            # POSIX venv (versioned subdir resolved below)
):
    if venv_site.is_dir():
        if venv_site.name == "lib":
            for sub in venv_site.glob("python*/site-packages"):
                if str(sub) not in sys.path:
                    sys.path.insert(0, str(sub))
        elif str(venv_site) not in sys.path:
            sys.path.insert(0, str(venv_site))

if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

# Keep pytest temp artifacts inside the project instead of the system temp
# (sandboxed shells may deny writes elsewhere — see DECISIONS.md D10).
os.environ.setdefault("TMP", str(ROOT))
os.environ.setdefault("TEMP", str(ROOT))

import pytest

print(f"Running pytest {pytest.__version__} with Python {sys.version.split()[0]}...")
ret = pytest.main([
    str(BACKEND / "tests"),
    "-c", str(BACKEND / "pytest.ini"),
    "-v",
])
print(f"Pytest exit code: {ret}")
sys.exit(ret)
