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

Open http://127.0.0.1:5000 in your browser. Choose a resume and a job from
the library and select **Load selected samples**, or paste text/upload
.txt/.pdf/.docx files. Pick the model name and press Review. The small
baseline pair in `samples/` is available for a first try.

Note: without Ollama running, the app still works but returns a plain
keyword comparison labeled "Keyword draft (no LLM)" instead of an LLM review.

## Project layout

- `app.py` — Flask routes, form + file upload handling (Role 1)
- `reviewer.py` — LLM call plus keyword fallback (Role 1 shape, Member 2 prompts)
- `file_reader.py` — reads .txt/.pdf/.docx uploads into plain text (Role 1)
- `check_setup.py` — verifies Python, packages, Ollama, and model
- `templates/` — one page (`index.html`) on a shared layout (`base.html`)
- `static/style.css` — all styling, no framework
- `samples/` — one small baseline pair using public resume/job text
- `data/resumes/resumes.jsonl` — 2,484 resume examples across 24 occupations
- `data/jobs/` (8 files) — public internship postings with source URLs
- `data/README.md` — resume source, license, redaction, and import instructions
- `data/import_resume_library.py` — converts the source CSV to the app library
- The sample picker (`POST /load-sample`) loads from `data/`
- `eval/test_pairs.py` — runs 5 resume/job pairs, saves `eval/results.json`
- `annotated/` — study copy of the code with how-it-works explanations
  (start at `annotated/README.md`; never edit these to fix the app)
- `eval/test_reviewer.py` — checks malformed LLM skill lists are sanitized

## Sample data (for the LLM to look at)

The resume library contains human-authored public resume examples from
LiveCareer, not AI-generated text or actual job applications. It covers 24
occupations, with contact-like phone and email strings redacted. The source is
CC0 1.0; see `data/README.md` for attribution and regeneration instructions.
The eight job descriptions are real public internship postings, trimmed to
role-relevant sections; each file has its source URL and retrieval date.

Five evaluation pairs cover information technology, engineering, finance,
teaching, and healthcare resume examples against sourced internships. See
`eval/test_pairs.py` and `eval/results.json` for pair IDs and measured output.

## Status

- Milestone 1: verified. Real LLM review via Ollama (`qwen3:4b`, thinking off)
  returns structured results; keyword fallback covers outages. See
  `eval/results.json` for the current five-pair run.
- Milestone 2: Flask interface, .txt/.pdf/.docx uploads, structured
  results page with match score + disclaimer. Done.
- Advanced feature: Option B rewrites a chosen section using only resume facts;
  its prompt and fallback are in `reviewer.py`.
- Evaluation: `eval/test_pairs.py` runs five pairs from the 2,484-resume library;
  latest raw results and analysis are in `eval/results.json` and `eval/EVAL.md`.
  Latest run: all 5 used the real model; scores 45/45/55/45/45 and latency
  102–424 s. Output shape is unit-tested; see `eval/EVAL.md` for limits.
- Report: `report.md` contains all 10 report sections (PDF builds to 5 pages);
  Role 1 contribution is in `contribution_role1.md`.
- Role 1 contribution summary: see `contribution_role1.md`.

## Submission (UBLearns, due Dec 7)

Three deliverables, all built locally (never pushed):

1. **Source ZIP**: run `python make_zip.py` → `submission/source_code.zip`
   (code, templates, jobs, samples, eval, plus a 30-record resume sample;
   the full 16 MB library regenerates via `data/import_resume_library.py`).
2. **Report PDF**: add screenshots as `shots/form.png`, `shots/results.png`,
   `shots/improve.png`, fill in member names, run
   `pip install fpdf2` once, then `python make_pdf.py` → `report.pdf` (5 pages).
3. **Contribution statements**: `contribution_role1.md` (done, add name/ID),
   `contribution_member2.md` + `contribution_member3.md` (drafts for them).

Still open before submitting: screenshots, member names/IDs, and the final
`eval/` numbers once the real-LLM five-pair run finishes.

## Team workflow

- `main` stays working. Feature work goes on branches:
  `git checkout -b feature/short-name` → commit → open a PR → review → merge.
- Pull before starting: `git pull origin main`
- Messages look like `feat: ...`, `fix: ...`, `docs: ...`, `chore: ...`

## Roles

- Role 1 (frontend + app wiring): `app.py`, `file_reader.py`, templates, CSS
- Member 2 (LLM + prompts): `reviewer.py` → `ask_ollama()`
- Member 3 (evaluation + advanced feature): tests, samples, analysis
