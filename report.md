# AI-Powered Resume Reviewer — Technical Project Report (draft)

CSE 368, Fall 2026. Team of three. App: Flask + locally running LLM (Ollama, `qwen3:4b`).
Convert to PDF before submitting to UBLearns.

## 1. Introduction and project motivation

Hiring runs on keyword matching, and students rarely get told why their resume
fails a screen. We built a small web app where a student pastes a resume and a
job description and gets back a structured review: what matches, what is missing,
how to improve, and a rough fit score. Everything runs locally, so no resume data
ever leaves the machine — that privacy property is the main reason for the
local-LLM requirement, and it shaped the whole design.

## 2. Application architecture and design

One Flask process, no database, no JavaScript build — the same shape as the
minilab reference project. Request flow:

1. `templates/index.html` collects resume + job text (paste or .txt/.pdf/.docx
   upload) plus an Ollama model name.
2. `app.py` extracts text (`file_reader.py`), including a library picker
   (`POST /load-sample`) that preloads any of the 15 resumes / 8 jobs in `data/`.
3. `reviewer.py` tries the local LLM first; any failure falls back to keyword
   matching so the demo never dies on stage.
4. The same page renders the structured result: overall assessment, matching and
   missing skills, experience notes, recommendations, keywords, and a 0–100 score
   with a written disclaimer.
5. Option B lives on the same page: pick a section, get a rewrite grounded only
   in resume facts (`POST /improve`).

## 3. Technologies and LLM models used

Python 3.14, Flask 3.1, pypdf, python-docx, plain Jinja templates plus one CSS
file. LLM: `qwen3:4b` through Ollama's local HTTP API (`/api/generate`, JSON
mode, chain-of-thought disabled). Only the standard library (`urllib`) talks to
Ollama, so there is nothing extra to install. A review takes about 2 minutes on a
laptop GPU; the app timeout is 10 minutes for long inputs.

## 4. Prompt engineering approach

Both prompts share three rules: reply in JSON with exact keys, use only facts
from the resume text, and never invent experience. The review prompt adds
"keep the overall to 3–4 sentences" after early outputs rambled, plus an
explicit "the score is a rough fit estimate, not a hiring probability."
The rewrite prompt (Option B) goes further: if a job requirement is absent from
the resume, the model must say so in its reasoning instead of inventing it.
 verified this behavior in testing (see section 8).

## 5. Implementation details and screenshots

Role 1 (frontend + wiring): `app.py`, `file_reader.py`, both templates, the CSS,
`check_setup.py` (verifies Python, packages, Ollama, model, samples), and the
`data/` library with its picker. Member 2 owns prompt quality inside
`reviewer.py`'s fixed function shapes; Member 3 owns `eval/` and this report's
sections 7–9. [Screenshots: main form, review output, Option B rewrite — capture
at demo time and paste here.]

## 6. Description of the advanced feature (Option B: Resume Improvement Assistant)

The user selects a section (Summary, Work Experience, Projects, Skills, Whole
Resume) and receives a rewritten version tuned to the job posting, a short
explanation of what changed and why, and the job keywords worked in. The
anti-invention rule is the whole point of the feature: a rewrite that adds
skills the student lacks is worse than no rewrite. In the verified test
(Projects section, backend resume vs backend posting) the model reframed real
projects and correctly declined to add anything, listing Flask/SQLAlchemy/
PostgreSQL/pytest/Docker/Python/Linux as worked-in keywords — all present in
the resume. Without an LLM running, the feature says so honestly and suggests
only real missing keywords instead of fake prose.

## 7. Testing methodology and results

Five resume/job pairs with known expectations (see README matrix), run through
the real model via `eval/test_pairs.py`; full output in `eval/results.json`,
analysis in `eval/EVAL.md`. Skill identification was correct in all 5 runs;
missing-skill lists matched the postings; no invented jobs or skills appeared.
Two real problems surfaced: match scores clustered at 65 for four pairs of
clearly different fit, and 2 of 5 runs contained a stray integer inside a skill
list. Both are documented as limitations, not hidden.

## 8. Examples of incorrect outputs or hallucinations

(a) Score insensitivity: a backend resume against a Python backend posting (10
matching skills) scored 65 — identical to a frontend resume against the same
posting with zero backend skills. Anyone reading the number alone would conclude
equal fit; the skill lists tell the true story. (b) Dirty JSON: a bare `1`
appeared inside skill lists twice, rendering as a stray bullet on the page.
(c) One soft overstatement: the weak-fit review called a frontend-only resume
"aligned with backend development" while its own missing list contradicted it.
No fabricated employers, dates, or skills were observed in 6 LLM calls.

## 9. Limitations and possible improvements

Local 4b models hedge: flat scores, cautious prose, ~2-minute latency. The score
needs calibration (or removal) since it currently adds noise, not signal. The
JSON needs field validation before rendering. The keyword fallback has no
synonyms ("JS" ≠ "JavaScript" to it). Next steps the team discussed: score
calibration against the 5-pair expectations, a validation pass over model JSON,
embedding-based skill matching (Option A groundwork), and caching repeat reviews.

## 10. Contributions of each group member

- Role 1 (frontend + application): UI, text/file input, uploads, results display,
  setup checker, sample library wiring, eval harness, integration of all parts.
- Member 2 (LLM + prompts): Ollama setup, `ask_ollama` implementation, prompt
  tuning (brevity rule, anti-invention rules, JSON schema).
- Member 3 (evaluation + advanced feature): Option B behavior spec, 5-pair test
  design, real-data collection, hallucination analysis, report sections 7–9.
  [Names + IDs to be filled before submission.]
