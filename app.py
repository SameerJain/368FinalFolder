"""Flask front end for the resume reviewer.

GET  /  shows the form.
POST /  reads the pasted text or uploaded files, runs the review,
        and shows the results under the form.
POST /improve rewrites one resume section for the job.
"""

import json

from flask import Flask, render_template, request

from file_reader import MAX_CHARS, clip_text, pick_text
from llm import DEFAULT_MODEL
from reviewer import SECTIONS, analyze_resume, improve_section

MAX_UPLOAD_MB = 5
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024  # both uploads together


def _page(
    resume_text="",
    job_text="",
    model=DEFAULT_MODEL,
    result=None,
    error=None,
    improvement=None,
    warning=None,
):
    return render_template(
        "index.html",
        resume_text=resume_text,
        job_text=job_text,
        model=model,
        result=result,
        error=error,
        warning=warning,
        sections=SECTIONS,
        improvement=improvement,
        max_chars=MAX_CHARS,
        max_upload_mb=MAX_UPLOAD_MB,
    )


def _cut_warning(resume_cut, job_cut):
    names = [name for name, cut in (("resume", resume_cut), ("job description", job_cut)) if cut]
    if not names:
        return None
    subject = " and ".join(names)
    plural = len(names) > 1
    return (
        f"The {subject} {'were' if plural else 'was'} longer than {MAX_CHARS:,} characters "
        f"and {'were' if plural else 'was'} cut to the first {MAX_CHARS:,}. "
        "Only that part was reviewed."
    )


@app.route("/", methods=["GET", "POST"])
def index():
    resume_text = job_text = ""
    model = DEFAULT_MODEL
    result = error = warning = None

    if request.method == "POST":
        model = request.form.get("model", "").strip() or DEFAULT_MODEL
        # Keep whatever was pasted so the form isn't wiped if an upload fails.
        resume_text = request.form.get("resume_text", "").strip()
        job_text = request.form.get("job_text", "").strip()
        try:
            resume_text = pick_text(resume_text, request.files.get("resume_file"))
            job_text = pick_text(job_text, request.files.get("job_file"))
        except ValueError as exc:
            error = str(exc)
        else:
            if not resume_text or not job_text:
                error = "Please provide both a resume and a job description (paste text or upload a file)."
            else:
                resume_text, resume_cut = clip_text(resume_text)
                job_text, job_cut = clip_text(job_text)
                warning = _cut_warning(resume_cut, job_cut)
                result = analyze_resume(resume_text, job_text, model)

    return _page(resume_text, job_text, model, result, error, warning=warning)


@app.route("/improve", methods=["POST"])
def improve():
    resume_text = request.form.get("resume_text", "").strip()
    job_text = request.form.get("job_text", "").strip()
    model = request.form.get("model", "").strip() or DEFAULT_MODEL
    section = request.form.get("section", "Whole Resume")

    review = None
    raw_review = request.form.get("review_json", "")
    if raw_review:
        try:
            review = json.loads(raw_review)
        except (TypeError, ValueError):
            review = None

    if not resume_text or not job_text:
        return _page(
            resume_text,
            job_text,
            model,
            result=review,
            error="Please provide both a resume and a job description before rewriting a section.",
        )

    improvement = improve_section(section, resume_text, job_text, model)
    return _page(resume_text, job_text, model, result=review, improvement=improvement)


@app.errorhandler(413)
def upload_too_large(_error):
    message = f"The upload is over {MAX_UPLOAD_MB} MB. Try a smaller file or paste the text instead."
    return _page(error=message), 413


if __name__ == "__main__":
    # Debug mode reloads on save. Only safe because it's bound to localhost.
    app.run(host="127.0.0.1", port=5000, debug=True)
