"""Resume Reviewer web app — Role 1: frontend + application wiring.

Runs with plain Flask (same style as the minilab guide):
one app file, one templates folder, one CSS file, no JavaScript build.

Pages:
  GET  /  -> empty form
  POST /  -> read the inputs, run the analysis, show form + results
  POST /load-sample -> preload a resume + job from the data/ library
  POST /improve -> Option B section rewrite (re-runs the review too)
"""

import json
from functools import lru_cache
from pathlib import Path

from flask import Flask, render_template, request

from file_reader import pick_text
from reviewer import SECTIONS, analyze_resume, improve_section

# HOW THIS FILE WORKS (study guide):
# Flask maps URLs to Python functions. @app.route("/b") above a function
# means "when the browser visits /b, run this and send back what it returns".
# - request holds everything the browser sent: request.form (typed text and
#   dropdown choices) and request.files (uploaded files).
# - render_template("index.html", resume_text=...) fills the {{ ... }}
#   placeholders in the template and returns a full HTML page.
# - Nothing is stored on the server: every page is built fresh from what the
#   last form submitted. That is why the improve form carries the resume and
#   job along as hidden fields (see templates/index.html).
# The three routes: "/" shows the form and the review, "/load-sample" fills
# the form from the data/ library, "/improve" rewrites one section (Option B).

app = Flask(__name__)
DATA_DIR = Path(__file__).resolve().parent / "data"
# Reject anything bigger than 2 MB (same limit as minilab).
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024


@app.route("/", methods=["GET", "POST"])
def index():
    # GET vs POST, the core web idea: GET = "show me the blank form",
    # POST = "here is my filled-in form, do something with it". One function
    # handles both. On GET we skip the if-block and render empties; on POST
    # request.form/request.files hold the submission (see the guide at top).
    # Defaults for a fresh page load (GET): empty form, no results.
    resume_text = ""
    job_text = ""
    model = "qwen3:4b"
    result = None
    error = None
    improvement = None
    resumes, jobs = library_files()

    if request.method == "POST":
        # Textareas always exist; file inputs may be empty.
        resume_text = pick_text(
            request.form.get("resume_text", ""),
            request.files.get("resume_file"),
        )
        job_text = pick_text(
            request.form.get("job_text", ""),
            request.files.get("job_file"),
        )
        model = request.form.get("model", "qwen3:4b").strip() or "qwen3:4b"

        # Both sides are required. Show the form again with an error.
        if not resume_text or not job_text:
            error = "Please provide both a resume and a job description (paste text or upload a file)."
        else:
            result = analyze_resume(resume_text, job_text, model=model)

    return render_template(
        "index.html",
        resume_text=resume_text,
        job_text=job_text,
        model=model,
        result=result,
        error=error,
        sections=SECTIONS,
        improvement=improvement,
        resumes=resumes,
        jobs=jobs,
    )


def library_files():
    return (
        [(row["id"], f'{row["category"].title()} resume ({row["id"]})') for row in resume_records()],
        sorted((p.name, p.stem.replace("_", " ").title()) for p in (DATA_DIR / "jobs").glob("*.txt")),
    )


@lru_cache(maxsize=1)
def resume_records():
    # lru_cache = "remember the answer". Reading + parsing 16 MB of JSONL on
    # EVERY page view would make each click take seconds. maxsize=1 keeps one
    # cached copy: first visitor pays the cost, everyone after is instant.
    # Trade-off: if the file changes while the server runs, the app keeps
    # serving the old copy until restart. Fine for a demo, wrong for live data.
    with (DATA_DIR / "resumes" / "resumes.jsonl").open(encoding="utf-8") as source:
        return [json.loads(line) for line in source]


@app.route("/load-sample", methods=["POST"])
def load_sample():
    resume_name = request.form.get("resume_sample", "")
    job_name = request.form.get("job_sample", "")
    resumes, jobs = library_files()
    resume_text = next((row["resume_text"] for row in resume_records() if row["id"] == resume_name), "")
    job_text = (DATA_DIR / "jobs" / job_name).read_text(encoding="utf-8") if job_name in {n for n, _ in jobs} else ""
    return render_template(
        "index.html", resume_text=resume_text, job_text=job_text,
        model="qwen3:4b", result=None, error=None, sections=SECTIONS,
        improvement=None, resumes=resumes, jobs=jobs,
    )


@app.route("/improve", methods=["POST"])
def improve():
    """Option B: rewrite one resume section. Carries the resume + job
    along as hidden form fields so no server-side session is needed."""
    resume_text = request.form.get("resume_text", "")
    job_text = request.form.get("job_text", "")
    model = request.form.get("model", "qwen3:4b").strip() or "qwen3:4b"
    section = request.form.get("section", "Whole Resume")

    # Re-run the review so the page still shows it above the rewrite.
    result = analyze_resume(resume_text, job_text, model=model)
    improvement = improve_section(section, resume_text, job_text, model=model)
    resumes, jobs = library_files()

    return render_template(
        "index.html",
        resume_text=resume_text,
        job_text=job_text,
        model=model,
        result=result,
        error=None,
        sections=SECTIONS,
        improvement=improvement,
        resumes=resumes,
        jobs=jobs,
    )


if __name__ == "__main__":
    # Debug mode reloads on save. Fine for class demos, not for hosting.
    app.run(host="127.0.0.1", port=5000, debug=True)
