"""Check that the app and the local LLM are set up.

    python check_setup.py

Checks Python, the pip packages, the sample files, that Ollama is running
with the model pulled, and finally sends the model one short prompt to
prove Python gets an answer back. Says how to fix anything missing.
Exits 0 when ready.
"""

import sys
import time
from pathlib import Path

from llm import DEFAULT_MODEL, generate_json, list_models

HERE = Path(__file__).resolve().parent

# (import name, pip name)
DEPENDENCIES = [("flask", "flask"), ("pypdf", "pypdf"), ("docx", "python-docx")]


def check_python():
    ok = sys.version_info >= (3, 10)
    print(f"[{'ok' if ok else 'MISSING'}] Python {sys.version.split()[0]}")
    if not ok:
        print("  Install Python 3.10 or newer: https://www.python.org/downloads/")
    return ok


def check_packages():
    all_ok = True
    for import_name, pip_name in DEPENDENCIES:
        try:
            __import__(import_name)
            print(f"[ok] package '{pip_name}' installed")
        except ImportError:
            print(f"[MISSING] package '{pip_name}'. Run: pip install -r requirements.txt")
            all_ok = False
    return all_ok


def check_ollama():
    """Return the list of pulled models, or None if Ollama isn't running."""
    try:
        models = list_models()
        print(f"[ok] Ollama is running ({len(models)} model(s) pulled)")
        return models
    except Exception:
        print("[MISSING] Ollama is not running.")
        print("  1. Install it: https://ollama.com/download")
        print("  2. Start it: ollama serve")
        print(f"  3. Pull a model: ollama pull {DEFAULT_MODEL}")
        return None


def check_model(models):
    if models is None:
        return False
    # Ollama lists untagged models as name:latest.
    wanted = DEFAULT_MODEL if ":" in DEFAULT_MODEL else DEFAULT_MODEL + ":latest"
    if wanted in models:
        print(f"[ok] model '{wanted}' pulled")
        return True
    print(f"[MISSING] model '{wanted}'. Run: ollama pull {DEFAULT_MODEL}")
    if models:
        print(f"  (you have: {', '.join(models)})")
    return False


def check_answer():
    """Send one tiny prompt through llm.py, the same path the app uses."""
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}
    start = time.time()
    try:
        reply = generate_json(DEFAULT_MODEL, "Reply with JSON only.", 'Reply with {"ok": true}.', schema, timeout=180)
    except Exception as exc:
        print(f"[MISSING] '{DEFAULT_MODEL}' didn't answer: {exc}")
        return False
    if reply.get("ok") is not True:
        print(f"[MISSING] '{DEFAULT_MODEL}' answered, but not with the expected JSON: {reply}")
        return False
    print(f"[ok] '{DEFAULT_MODEL}' answered a test prompt in {time.time() - start:.0f} s")
    return True


def check_samples():
    ok = True
    for name in ("samples/sample_resume.txt", "samples/sample_job.txt"):
        if (HERE / name).exists():
            print(f"[ok] {name} found")
        else:
            print(f"[MISSING] {name}")
            ok = False
    return ok


def main():
    print("Resume Reviewer setup check\n")
    results = [check_python(), check_packages(), check_samples()]
    models = check_ollama()
    model_ready = check_model(models)
    results += [models is not None, model_ready, model_ready and check_answer()]

    print()
    if all(results):
        print("Ready. Run: python app.py, then open http://127.0.0.1:5000")
        return 0
    print("Not ready yet. Fix the MISSING items above and run this again.")
    print("(The app still opens without Ollama, but reviews fall back to a keyword draft.)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
