"""Setup checker for the Resume Reviewer app.

Run this before starting the app:

    python check_setup.py

It checks everything Milestone 1 needs and tells you exactly
what to fix if something is missing:

  1. Python version
  2. Required packages (flask, pypdf, python-docx)
  3. Ollama running locally
  4. A pulled model (default: qwen3:4b)
  5. Sample files present

Exit code 0 means ready to run `python app.py`.
Exit code 1 means something needs fixing (read the messages).
"""

# HOW THIS FILE WORKS (study guide): five tiny checks, same shape each time.
# - check_python: sys.version_info is a tuple, so (3, 10) compares versions
#   without parsing strings.
# - check_packages: __import__ imports by string name inside try/except, so
#   one missing package prints a fix hint instead of crashing the script.
# - check_ollama: plain urllib GET on /api/tags. Any exception (connection
#   refused = Ollama not running) means "missing" with install/start/pull steps.
# - check_model: the tags reply lists pulled models; we just look for ours.
# - check_samples / check_resume_library: Path(...).exists() guards.
# main() collects booleans and exits 0 only if ALL passed — the Unix
# convention (0 = success) that autograder scripts rely on.

import json
import sys
import urllib.request
from pathlib import Path

# Change this if the team switches models.
DEFAULT_MODEL = "qwen3:4b"

# (import name, pip name) for each dependency.
DEPENDENCIES = [
    ("flask", "flask"),
    ("pypdf", "pypdf"),
    ("docx", "python-docx"),
]


def check_python():
    """Need Python 3.10 or newer."""
    ok = sys.version_info >= (3, 10)
    print(f"[{'ok' if ok else 'MISSING'}] Python {sys.version.split()[0]}", end="")
    if not ok:
        print(" — install Python 3.10+ from https://www.python.org/downloads/")
    else:
        print()
    return ok


def check_packages():
    """Each dependency must import."""
    all_ok = True
    for import_name, pip_name in DEPENDENCIES:
        try:
            __import__(import_name)
            print(f"[ok] package '{pip_name}' installed")
        except ImportError:
            print(f"[MISSING] package '{pip_name}' — run: pip install -r requirements.txt")
            all_ok = False
    return all_ok


def check_ollama():
    """Ollama must answer at localhost:11434. Returns model list or None."""
    try:
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=5) as reply:
            models = [m["name"] for m in json.loads(reply.read().decode())["models"]]
        print(f"[ok] Ollama is running ({len(models)} model(s) found)")
        return models
    except Exception:
        print("[MISSING] Ollama is not running.")
        print("  1. Install it: https://ollama.com/download")
        print("  2. Start it: ollama serve")
        print(f"  3. Pull a model: ollama pull {DEFAULT_MODEL}")
        return None


def check_model(models):
    """The default model must be pulled."""
    if models is None:
        return False
    short = [m.split(":")[0] for m in models]
    if DEFAULT_MODEL in models or DEFAULT_MODEL.split(":")[0] in short:
        print(f"[ok] model '{DEFAULT_MODEL}' available")
        return True
    print(f"[MISSING] model '{DEFAULT_MODEL}' not pulled — run: ollama pull {DEFAULT_MODEL}")
    if models:
        print(f"  (you have: {', '.join(models)})")
    return False


def check_samples():
    """Sample resume + job should exist for quick testing."""
    ok = True
    for name in ("samples/sample_resume.txt", "samples/sample_job.txt"):
        if Path(name).exists():
            print(f"[ok] {name} found")
        else:
            print(f"[MISSING] {name} not found")
            ok = False
    return ok


def check_resume_library():
    path = Path("data/resumes/resumes.jsonl")
    if not path.exists():
        print(f"[MISSING] {path} not found")
        return False
    with path.open(encoding="utf-8") as source:
        count = sum(1 for line in source if line.strip())
    print(f"[ok] resume library found ({count:,} records)")
    return count > 0


def main():
    print("Resume Reviewer setup check\n")
    results = [
        check_python(),
        check_packages(),
        check_samples(),
        check_resume_library(),
    ]
    models = check_ollama()
    results.append(models is not None)
    results.append(check_model(models))

    print()
    if all(results):
        print(f"Ready. Run: python app.py, then open http://127.0.0.1:5000")
        return 0
    print("Not ready yet — fix the MISSING items above, then re-run this script.")
    print("(The app still opens without Ollama, but reviews will be keyword drafts only.)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
