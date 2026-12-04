# AI Resume Reviewer (CSE 368 Semester Project)

A Flask web app that compares a resume against a job description using a
locally running LLM (Ollama). Milestone 1: basic working prototype.

## Getting it running (do this first)

You need Python 3.10+ and Ollama. The checker script verifies everything:

```bash
git clone https://github.com/SameerJain/368FinalFolder.git
cd 368FinalFolder
pip install -r requirements.txt
python check_setup.py
```

If the checker reports anything missing:

1. **Ollama not installed** — get it at https://ollama.com/download
2. **Ollama not running** — open a terminal and run `ollama serve`
   (leave it running in the background)
3. **No model pulled** — run `ollama pull qwen3:4b`
4. **Packages missing** — run `pip install -r requirements.txt`

When the checker says ready, start the app:

```bash
python app.py
```

Open http://127.0.0.1:5000 in your browser. Paste a resume and a job
description (or upload .txt/.pdf/.docx files), pick the model name,
and press Review. Two sample files in `samples/` work for a first try.

Note: without Ollama running, the app still works but returns a plain
keyword comparison labeled "Keyword draft (no LLM)" instead of an LLM review.

## Project layout

- `app.py` — Flask routes, form + file upload handling (Role 1)
- `reviewer.py` — LLM call plus keyword fallback (Role 1 shape, Member 2 prompts)
- `file_reader.py` — reads .txt/.pdf/.docx uploads into plain text (Role 1)
- `check_setup.py` — verifies Python, packages, Ollama, and model
- `templates/` — one page (`index.html`) on a shared layout (`base.html`)
- `static/style.css` — all styling, no framework
- `samples/` — baseline demo pair used by the eval harness
- `data/resumes/` (15 files) + `data/jobs/` (8 files) — the test library;
  the app's sample picker (`POST /load-sample`) loads straight from it
- `eval/test_pairs.py` — runs 5 resume/job pairs, saves `eval/results.json`

## Sample data (for the LLM to look at)

The `data/` library is what the app pulls from — the sample picker on the
front page loads any of these straight into the form:

- `data/resumes/` (15): backend, frontend, fullstack, data analyst,
  data engineer, ML (x2), mobile, devops, security, QA, design,
  career-change, freshman, product analytics — all synthetic (fake names).
  Covers strong, average, and thin resumes on purpose.
- `data/jobs/` (8): Python backend (First Resonance), full-stack (Tessera Labs),
  security (Semgrep), full-stack AI education (Kira), 2x data analyst
  (Centene, Cafeyn), ML recommendations (Hook Music), data engineer.
  Real public postings, trimmed, source noted in each file.
- `samples/`: the baseline demo pair (`sample_resume.txt` + `sample_job.txt`).

Suggested test pairs for Member 3 (each should score differently):
1. `resume_backend.txt` + `job_python_backend.txt` (expect: strong match)
2. `resume_frontend.txt` + `job_fullstack.txt` (expect: strong match)
3. `resume_frontend.txt` + `job_python_backend.txt` (expect: weak, missing SQL/Docker)
4. `resume_backend.txt` + `job_fullstack.txt` (expect: medium, missing React/TS)
5. `sample_resume.txt` + `sample_job.txt` (expect: strong, baseline check)

No real people's data anywhere. Job postings are public listings;
resumes are invented (fake names, fake emails).

## Status

- Milestone 1: verified. Real LLM review via Ollama (`qwen3:4b`, thinking off)
  returns structured results in ~2 min (score 85 on the baseline pair,
  correctly flagged missing React/Docker). Keyword fallback covers outages.
- Milestone 2: Flask interface, .txt/.pdf/.docx uploads, structured
  results page with match score + disclaimer. Done.
- Advanced feature: Option B verified with the real LLM (Projects rewrite
  used only resume facts, no invented experience; ~2 min per call).

## Team workflow

- `main` stays working. Feature work goes on branches:
  `git checkout -b feature/short-name` → commit → open a PR → review → merge.
- Pull before starting: `git pull origin main`
- Messages look like `feat: ...`, `fix: ...`, `docs: ...`, `chore: ...`

## Roles

- Role 1 (frontend + app wiring): `app.py`, `file_reader.py`, templates, CSS
- Member 2 (LLM + prompts): `reviewer.py` → `ask_ollama()`
- Member 3 (evaluation + advanced feature): tests, samples, analysis
