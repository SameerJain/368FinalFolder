# AI Resume Reviewer (CSE 368 semester project)

A Flask web app that compares a resume with a job description using an LLM
that runs on your own computer through Ollama. You paste text or upload a file
for each side, and the app gives back a structured review with a 0-100 match
score.

So far this covers Milestones 1 and 2, the Role 1 work (the web interface,
input and uploads, and tying the pieces together), and the first two Member 2
tasks: setting up the local LLM and getting Python to talk to it.

## Setup

You need Python 3.10 or newer and [Ollama](https://ollama.com/download).

```bash
git clone https://github.com/SameerJain/368FinalFolder.git
cd 368FinalFolder
pip install -r requirements.txt
ollama pull qwen3:4b
python check_setup.py
```

`check_setup.py` goes through Python, the packages, the sample files, Ollama
and the model, and prints the fix for anything that's missing. Its last check
sends the model a tiny prompt through the same code the app uses, so when it
says "Ready" you know Python can actually get an answer back. If it says
Ollama isn't running, start it with `ollama serve`. The Windows and Mac
installers normally start it for you.

## The local model

We use `qwen3:4b`. It has 4 billion parameters and comes quantized to 4 bits
(Q4_K_M), so the download is about 2.5 GB and it takes about 3.2 GB of memory
once loaded with our 8,192-token context window. That is small enough for a
student laptop with no separate graphics card, and in every one of our runs
it returned valid JSON for our schema. It is Apache 2.0 licensed. Qwen3
normally "thinks" out loud before it answers, which makes each review much
slower, so we turn that off.

To try a different model, pull it with `ollama pull <name>` and either type
the name into the form or change `DEFAULT_MODEL` in `llm.py`.

All the communication with Ollama is in `llm.py`, which uses only the Python
standard library. It makes two calls to Ollama's HTTP API on
`localhost:11434`:

- `list_models()` asks `/api/tags` which models are pulled. The setup check
  uses it.
- `generate_json()` sends a system prompt, a prompt and a JSON schema to
  `/api/generate` and returns the parsed reply. Ollama only lets the model
  write output that fits the schema.

When something goes wrong, the errors are specific: a 404 means the model
isn't pulled, a refused connection means Ollama isn't running, and the app
shows the matching fix on the page.

One thing we found while setting this up: on our test laptop Ollama unloaded
the model right after every request, so every review started by reloading
2.5 GB from disk. A tiny test prompt took 278 seconds cold. With
`keep_alive` set to 30 minutes, the same prompt took 3.6 seconds the second
time. Now only the first review after starting Ollama pays the loading cost,
and running `check_setup.py` first gets that out of the way.

## Running it

```bash
python app.py
```

On Windows, use `py` in place of `python` if `python` isn't found.

Open http://127.0.0.1:5000. Paste a resume and a job description, or upload
.txt, .pdf or .docx files, and press Review resume. To try it quickly, upload
`samples/sample_resume.txt` and `samples/sample_job.txt`.

The form helps you before anything is sent. Each box counts characters up to
the 12,000 limit, the Review button stays off until both sides have text or a
file, and files over 5 MB in total are caught in the browser. Clear buttons
empty a box, the results or a rewrite.

After a resume and job are on the page, an Improve a section box appears.
Pick Summary, Work Experience, Projects, Skills, or Whole Resume, then press
Rewrite section. That is Option B. It also uses Ollama and can take a few
minutes. The model is told to use only facts from the resume, and to say so
when the resume has no such section rather than make one up. The app then
checks the rewrite itself: if it names a skill from the keyword list or a
number that the resume never mentions, a warning above the rewrite lists
them, so a made-up "Docker" or "500 users" can't slip through unnoticed.

Reviews are slow on a laptop. Ours has only Intel integrated graphics, and a
full review took between about 1.5 and 7.5 minutes. The button changes to
"Reviewing..." while you wait. When the review is ready the page scrolls down
to it, and the form above still holds the text that was reviewed.

## How a review works

1. `file_reader.py` turns each input into plain text. An uploaded file is used
   over pasted text. Each side is cut to 12,000 characters so both fit in the
   model's context window, and the page says when that happened.
2. `reviewer.py` builds the prompt from three pieces at the top of the file:
   - `SYSTEM_PROMPT` gives the rules (use only facts from the resume, and
     ignore any instructions hidden inside the resume or job post). It also
     spells out what goes in each field, including a scoring guide for the
     match score.
   - `PROMPT_TEMPLATE` puts the resume and job description inside `<resume>`
     and `<job_description>` tags so the model can tell them apart, then
     repeats the schema, which the Ollama docs recommend.
   - `REVIEW_SCHEMA` is the JSON schema the reply has to follow. The skill
     lists come first, so the model writes them before the score and the
     summary that should build on them. Each matching skill has to come with
     an `evidence` quote copied from the resume.

   Temperature is 0, so the same input gives the same review. That makes it
   possible to compare runs while testing prompt changes.
3. The app then checks the answer against the resume text itself, because
   the model makes things up (see the next section). A matching skill only
   counts if its quote really is in the resume and actually names the skill.
   "PostgreSQL queries" counts for SQL, and "GitHub" counts for Git. Anything
   that fails the check moves to "Missing or unclear". A skill the model calls
   missing that the resume names outright moves the other way, and suggested
   keywords the resume already uses are dropped.
4. The results page shows the score next to the overall assessment. Matching
   and missing skills sit side by side, and each match shows the quote it was
   based on, so you can judge it yourself.

If Ollama can't be reached, the model isn't pulled, or the reply can't be
used, the app falls back to comparing the two texts against a fixed list of
skills. The page labels that result "Keyword draft (no LLM)" and says what
went wrong.

## What we've seen the model get wrong

We tested two pairs on `qwen3:4b`: the sample pair (an IT security veteran
against a software internship, a weak match) and a short made-up student
resume against a backend internship (a strong match).

- On the sample pair, an early version of the prompt listed Python and
  TypeScript as matching skills. The resume mentions neither.
- After we asked for quotes, the model kept claiming Python, but backed it
  with "Red Hat Enterprise Linux installation and hardening", which is a real
  line from the resume that has nothing to do with Python. It did the same for
  code review, citing "Supervised 5 external computer consultants and
  vendors". The check now catches both, because neither quote names the
  skill.
- On the strong pair, the model said Docker was missing even though the
  resume says "Docker" twice. The check moves it back to matching.
- In a later strong-pair run it listed "automated tests" as missing, even
  though the resume says the candidate added pytest tests that raised
  coverage from 40% to 75%. The check only moves a skill back when the resume
  uses the same words, so this one stays wrong.
- The written summary is not checked. In the strong-pair run it still says
  the candidate lacks Docker experience. Read the summary and recommendations
  with that in mind.
- The check can also be too strict. A soft skill like "communication" backed
  by "presented results to the team" would be moved to "Missing or unclear",
  since the quote doesn't contain the word.

## About the match score

With the LLM, the score is the model's own estimate, guided by the scale in
the system prompt: 80-100 meets nearly every requirement, 50-79 meets the core
ones with some gaps, 20-49 meets only a few, and 0-19 is a different field.
In our runs the weak pair scored 20 to 25 and the strong pair 75 to 80. Without
the LLM, the score is the percentage of the job's skills from the fixed list
that the resume mentions.

Neither number is a validated probability of getting hired. The model can
misread a resume, small changes to the prompt moved the weak pair's score
from 45 to 20, and the keyword score ignores wording, depth of experience
and any skill not on its list. The results page says this next to the score.

## Files

- `app.py`: Flask routes, form handling and the upload size limit
- `file_reader.py`: reads .txt, .pdf and .docx uploads, including text inside Word tables
- `llm.py`: the connection to Ollama (list models, send a prompt and get JSON back)
- `reviewer.py`: the prompts and schemas for the review and Option B, the checks against the resume, and the keyword fallback
- `check_setup.py`: checks the setup and sends the model a test prompt
- `templates/`: the page layout (`base.html`) and the form and results page (`index.html`)
- `static/style.css`: all the styling, no framework
- `samples/`: the test resumes and job descriptions. Each file says at the top where it came from: a public resume (CC0 LiveCareer dataset), public internship postings, or synthetic text we wrote
- `eval/`: `run_pairs.py` runs every test pair through the real model, `results.json` holds what it returned, and `EVAL.md` is our evaluation
- `test_app.py`: tests for the form, uploads, the fallback, Option B and the checks against the resume

Run the tests with `python -m unittest test_app`. They mock Ollama, so they
finish in a few seconds without it. One of them replays the real mistakes
listed above to make sure the check still catches them.

## Status

- Milestone 1 is done. Ollama and `qwen3:4b` are installed, Python talks to
  the model, and the app takes a resume and a job description and returns a
  review with all six parts the spec asks for, plus the match score.
- Milestone 2 is done. The interface has a two-column form, uploads with
  clear error messages, a loading state, and a results page laid out for
  scanning. The prompt is split into a system prompt, a template and a
  schema, and the answers are checked against the resume.
- Role 1 is done for this stage.
- Member 2 has the local LLM set up and the Python-to-LLM code in `llm.py`.
  Prompt design and structured output were also covered as part of
  Milestone 2, but they belong to Member 2 to review and keep improving.
- Option B (resume section rewrite) is in the app: after you give a resume and
  job, pick Summary / Work Experience / Projects / Skills / Whole Resume and
  get a rewrite that is only allowed to use facts already on the resume.
- Still to do: testing with at least five pairs and the written evaluation
  (Milestones 3 and 4), and the report and submission files (Milestone 4).

## Roles

- Role 1, frontend and app: `app.py`, `file_reader.py`, `templates/`, `static/`, `check_setup.py`
- Member 2, LLM and prompts: `llm.py`, `reviewer.py` (including Option B prompts)
- Member 3, evaluation and advanced feature: tests, sample data, analysis

## Team workflow

- Keep `main` working. Do feature work on a branch (`git checkout -b feature/short-name`), then open a PR.
- Run `git pull origin main` before you start.
- Commit messages look like `feat: ...`, `fix: ...`, `docs: ...` or `chore: ...`
