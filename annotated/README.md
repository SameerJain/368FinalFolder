# Annotated study copy (NOT the running code)

These are exact copies of the app's files with extra comments explaining
how everything works, line by line. Same idea as minilab's `annotated/`
folder. Read them in this order:

1. `check_setup.py` — the smallest file: plain functions, print, exit codes.
2. `app.py` — Flask routes: how a browser click becomes a Python function call.
3. `templates/base.html` then `templates/index.html` — what the user sees,
   and how `{{ ... }}` placeholders get filled in.
4. `static/style.css` — all visual styling, plain CSS, no framework.
5. `file_reader.py` — turning uploaded files into text.
6. `reviewer.py` — the LLM call, the prompts, and the keyword fallback.
7. `eval/test_pairs.py` — running the five test pairs.

Rule: never edit these to fix the app — edit the real files up one folder,
then re-copy. Anything here can drift out of date; the real files win.
