# AI Resume Reviewer (CSE 368 semester project)

A Flask web app that compares a resume with a job description using an LLM
that runs on your own computer through Ollama. You paste text or upload a file
for each side, and the app gives back a structured review with a 0-100 match
score. It can also rewrite one section of the resume for the job (Option B).

This covers Milestones 1 to 3: the web app, the connection to the local
model, the prompts, Option B, and an evaluation on five resume and job pairs
in [eval/EVAL.md](eval/EVAL.md).

## Why we built it

Students applying for internships often send one resume to many jobs and get
little feedback on how well it fits each one. An LLM can read a resume and a
job post side by side and say what matches and what's missing, which is the
kind of feedback a career center gives. But a small model also makes things
up, and a resume tool that invents skills does harm, because it nudges the
student to claim them. So the app treats the model's answer as a draft: code
checks each claimed skill against the resume before the page shows it.

Everything runs on the student's own computer. A resume holds a name, contact
details and a work history, and none of it is sent to an outside service.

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

Reviews are slow on a laptop. Ours has only Intel integrated graphics, and a
review took between about 30 seconds and 7.5 minutes. The first one after
starting Ollama is the slowest because it loads the model. The button
changes to "Reviewing..." while you wait. When the review is ready the page
scrolls down to it, and the form above still holds the text that was
reviewed.

## What it looks like

These use the store manager resume and the machine learning internship from
`samples/`.

The form, with a resume and a job description pasted in:

![The form with both boxes filled in](docs/screenshots/1-form.jpg)

The review. Each matching skill shows the line from the resume it was based
on, and the note under the score explains what the number means:

![The review with the score, matching and missing skills](docs/screenshots/2-review.jpg)

An Option B rewrite of the Skills section. The model added "machine
learning" and "data analysis", which the resume never mentions. Its own
explanation says it removed the machine learning label, but the rewrite
still has it. The app warns about both terms above the rewrite:

![A rewrite with a warning about skills the resume does not have](docs/screenshots/3-rewrite.jpg)

## How it fits together

```
browser: form and results page (templates/, static/)
   |
   |  POST /         review the resume
   |  POST /improve  rewrite one section (Option B)
   v
app.py: Flask routes, upload limit, error messages
   |-- file_reader.py: pasted text or a .txt, .pdf or .docx file -> plain text
   |-- reviewer.py: builds the prompts, checks the answers against the resume,
   |      |         falls back to a keyword comparison without Ollama
   |      v
   |   llm.py: HTTP to Ollama on localhost:11434
   |      v
   |   Ollama running qwen3:4b
   v
templates/index.html: renders the review and the rewrite
```

What we used:

- Python 3.10+ and Flask for the web app, with Jinja templates
- Plain HTML and CSS and a little JavaScript for the page, no framework
- pypdf and python-docx to read uploaded PDF and Word files
- Ollama to run `qwen3:4b` locally, called with `urllib` from the standard library
- `unittest` and `unittest.mock` for the tests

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
   the model makes things up (see below). A matching skill only counts if its
   quote really is in the resume and actually names the skill. "PostgreSQL
   queries" counts for SQL, and "GitHub" counts for Git. Anything that fails
   the check moves to "Missing or unclear". A skill the model calls missing
   that the resume names outright moves the other way, and suggested keywords
   the resume already uses are dropped.
4. The results page shows the score next to the overall assessment. Matching
   and missing skills sit side by side, and each match shows the quote it was
   based on, so you can judge it yourself.

If Ollama can't be reached, the model isn't pulled, or the reply can't be
used, the app falls back to comparing the two texts against a fixed list of
skills. The page labels that result "Keyword draft (no LLM)" and says what
went wrong.

## How the prompts changed

Our first prompt was one block of text. It listed the six parts, asked for
JSON using Ollama's plain JSON mode with no schema, and said to base
everything only on the resume. On the sample pair it listed Python and
TypeScript as matching skills, though the resume mentions neither, and it
scored that weak pair 45.

The second version split the prompt into the three pieces above and gave
Ollama a JSON schema in place of plain JSON mode. It defines each field,
gives a score scale with four bands, wraps the inputs in tags, tells the
model to ignore instructions inside them, and asks for a quote from the
resume for every matching skill. We also set the temperature to 0 so runs
could be compared. The weak pair dropped to 20.

Asking for quotes was not enough on its own. The prompt already said the
quote must show that exact skill, but the model kept claiming Python, now
backed by a real line from the resume that has nothing to do with Python. So
we added the check in code that a quote must actually name its skill.

## Option B: improving one section

After a review, an Improve a section box appears under it. You pick Summary,
Work Experience, Projects, Skills or Whole Resume and press Rewrite section.
`improve_section` in `reviewer.py` sends its own prompt (`IMPROVE_SYSTEM`,
`IMPROVE_TEMPLATE` and `IMPROVE_SCHEMA`) and gets back three things: the
rewritten text, a short explanation of what changed, and the job keywords
it worked in. The review stays on the page while you rewrite.

The prompt tells the model to use only facts from the resume, to say so
instead of adding anything the job asks for that the resume lacks, and to
leave the rewrite empty when the resume has no such section. A small model
still breaks those rules, so the app checks the rewrite too. If it names a
skill from the keyword list or a number that the resume never mentions, a
warning above the rewrite lists them, as in the third screenshot.

The check can't tell when a real number is attached to the wrong fact. In
our evaluation a rewrite said "4 major projects, achieving 3 successful"
approvals, where the resume has 4 projects still in progress and 6 approvals
already done. See example 3 in [eval/EVAL.md](eval/EVAL.md).

## Testing

`test_app.py` has 21 tests for the form, uploads, the fallback, Option B and
the checks against the resume. Run them with `python -m unittest test_app`.
They mock Ollama, so they finish in a few seconds without it. One of them
replays real mistakes the model made to make sure the check still catches
them.

To test the model itself, `eval/run_pairs.py` runs five resume and job pairs,
two consistency runs and three Option B rewrites through `qwen3:4b` and saves
every answer in `eval/results.json`. [eval/EVAL.md](eval/EVAL.md) answers the
five evaluation questions from the project spec with what we found.

## What we've seen the model get wrong

While building the app we tested two pairs: the sample pair (an IT security
veteran against a software internship, a weak match) and a short made-up
student resume against a backend internship (a strong match). The evaluation
has more examples.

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
- It also listed "automated tests" as missing, even though the resume says
  the candidate added pytest tests that raised coverage from 40% to 75%. The
  check only moves a skill back when the resume uses the same words, so this
  one stays wrong.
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
In the evaluation the five pairs scored 20, 60, 50, 20 and 45. Without the
LLM, the score is the percentage of the job's skills from the fixed list
that the resume mentions.

Neither number is a validated probability of getting hired. The model can
misread a resume, and the score is written before our checks fix the skill
lists, so the strong pair scored 60 while the model wrongly thought Docker
was missing. Small changes to the prompt moved the weak pair's score from
45 to 20. Even line breaks mattered: the strong pair scored 75 with the
Windows-style line breaks a browser sends and 60 without them, so `llm.py`
now sends one style. The keyword score ignores wording, depth of experience
and any skill not on its list. The results page says this next to the score.

## Limitations and what we would improve

- The score is written before the checks run, so it keeps the model's
  mistakes. We could recompute it from the corrected skill lists.
- The summary and recommendations aren't checked. Three of our five test
  pairs got a recommendation to add something the resume doesn't support.
- The Option B skill check only knows the 28 skills in `COMMON_SKILLS`, and
  the number check can't see which fact a number belongs to. Using the terms
  from the job description would widen the first.
- The quote check confirms that a skill is named, not how well the person
  knows it. An "Intro to Python" course counts as Python.
- In one review the model called the candidate "her", guessing from the
  name. A tool that judges job candidates shouldn't guess that.
- We tested one small model on one laptop with five pairs. A bigger model
  might make fewer mistakes, but would be much slower on this hardware.

## Test data and privacy

Every resume in `samples/` is either synthetic (written by us, with a note
at the top saying so) or from the public CC0 LiveCareer dataset with the
email and phone removed. The job descriptions are public internship
listings or synthetic. No real candidate's resume was used, and the app never
sends anything off the computer it runs on.

## Files

- `app.py`: Flask routes, form handling and the upload size limit
- `file_reader.py`: reads .txt, .pdf and .docx uploads, including text inside Word tables
- `llm.py`: the connection to Ollama (list models, send a prompt and get JSON back)
- `reviewer.py`: the prompts and schemas for the review and Option B, the checks against the resume, and the keyword fallback
- `check_setup.py`: checks the setup and sends the model a test prompt
- `templates/`: the page layout (`base.html`) and the form and results page (`index.html`)
- `static/style.css`: all the styling, no framework
- `samples/`: the test resumes and job descriptions, each with its source at the top
- `eval/`: `run_pairs.py` runs every test pair through the real model, `results.json` holds what it returned, and `EVAL.md` is our evaluation
- `docs/screenshots/`: the screenshots above
- `test_app.py`: the tests

## Status

- Milestone 1 is done. Ollama and `qwen3:4b` are installed, Python talks to
  the model, and the app takes a resume and a job description and returns a
  review with all six parts the spec asks for, plus the match score.
- Milestone 2 is done. The interface has a two-column form, uploads with
  clear error messages, a loading state, and a results page laid out for
  scanning. The prompt is split into a system prompt, a template and a
  schema, and the answers are checked against the resume.
- Milestone 3 is done. Option B is in the app, and the app warns when a
  rewrite names a skill or number the resume doesn't have. We tested five
  pairs plus consistency runs and three rewrites.
- Milestone 4 is done. The technical report, the three individual
  contribution statements and this source code were submitted on UBLearns.

## Roles

- Role 1, frontend and app: `app.py`, `file_reader.py`, `templates/`, `static/`, `check_setup.py`
- Member 2, LLM and prompts: `llm.py`, `reviewer.py` (including Option B prompts)
- Member 3, evaluation and advanced feature: tests, sample data, analysis

## Team workflow

- Keep `main` working. Do feature work on a branch (`git checkout -b feature/short-name`), then open a PR.
- Run `git pull origin main` before you start.
- Commit messages look like `feat: ...`, `fix: ...`, `docs: ...` or `chore: ...`
