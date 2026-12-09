"""Run the test pairs through the real model and save every answer.

    python eval/run_pairs.py

Needs Ollama running with qwen3:4b. Each run takes a few minutes on a
laptop, so the whole thing can take close to an hour. Results go to
eval/results.json after every run, with the model's raw reply next to what
the page showed after the checks, so EVAL.md can point at exactly what the
model got wrong and what the checks caught.
"""

import copy
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # so this runs without installing the app

import reviewer  # noqa: E402

SAMPLES = ROOT / "samples"
OUT = ROOT / "eval" / "results.json"

# (name, resume file, job file, what a careful human reader would say)
REVIEWS = [
    ("1 IT veteran vs software intern", "sample_resume.txt", "sample_job.txt",
     "Weak. Different field and no programming on the resume."),
    ("2 backend student vs backend intern", "student_backend_resume.txt", "backend_intern_job.txt",
     "Strong. Every required skill is there; only AWS is missing."),
    ("3 statistics student vs data analyst intern", "stats_student_resume.txt", "data_analyst_job.txt",
     "Medium. SQL, Excel and Python yes; Power BI no (Tableau instead)."),
    ("4 store manager vs ML intern", "retail_manager_resume.txt", "ml_intern_job.txt",
     "Very weak. Career change with one intro Python course and no ML."),
    ("5 frontend student vs full-stack intern", "frontend_student_resume.txt", "fullstack_intern_job.txt",
     "Medium. React and TypeScript yes; Next.js, Python backend and databases unclear or missing."),
    # Consistency: pair 2 again unchanged, then the same facts in other words.
    ("2 again, same input", "student_backend_resume.txt", "backend_intern_job.txt",
     "Should match run 2 exactly, since temperature is 0."),
    ("2 reworded, same facts", "student_backend_resume_reworded.txt", "backend_intern_job.txt",
     "Should be close to run 2."),
]

# Option B: (name, resume file, job file, section)
REWRITES = [
    ("IT veteran, Projects (resume has no Projects section)", "sample_resume.txt", "sample_job.txt", "Projects"),
    ("backend student, Work Experience", "student_backend_resume.txt", "backend_intern_job.txt", "Work Experience"),
    ("store manager, Skills for the ML job", "retail_manager_resume.txt", "ml_intern_job.txt", "Skills"),
]

# Keep a copy of each raw reply, because the checks edit it in place.
real_generate_json = reviewer.generate_json
raw = {}


def spy(*args, **kwargs):
    raw["reply"] = real_generate_json(*args, **kwargs)
    return copy.deepcopy(raw["reply"])


reviewer.generate_json = spy


def read(name):
    return (SAMPLES / name).read_text(encoding="utf-8")


def run(name, func, *args):
    print(f"{name}...", flush=True)
    raw.clear()
    start = time.time()
    shown = func(*args)
    seconds = round(time.time() - start)
    print(f"  done in {seconds} s, LLM used: {shown['llm_used']}", flush=True)
    return {"name": name, "seconds": seconds, "model_reply": raw.get("reply"), "shown": shown}


def main():
    results = {"model": reviewer.DEFAULT_MODEL, "reviews": [], "rewrites": []}
    for name, resume, job, expected in REVIEWS:
        entry = run(name, reviewer.analyze_resume, read(resume), read(job))
        results["reviews"].append({**entry, "resume": resume, "job": job, "expected": expected})
        OUT.write_text(json.dumps(results, indent=2), encoding="utf-8")
    for name, resume, job, section in REWRITES:
        entry = run(name, reviewer.improve_section, section, read(resume), read(job))
        results["rewrites"].append({**entry, "resume": resume, "job": job})
        OUT.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Saved to {OUT}")


if __name__ == "__main__":
    main()
