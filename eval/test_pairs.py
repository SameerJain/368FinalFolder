"""Run the 5 test pairs from the README and save the results.

Usage:
    python eval/test_pairs.py            # real LLM (slow, ~2 min per pair)
    python eval/test_pairs.py --fallback # keyword fallback only (fast)

Writes eval/results.json with every pair's score, skills, timing,
and whether the LLM was used. Member 3 uses this file for the report's
testing section. Prints a small table to the terminal as well.
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from reviewer import analyze_resume

MODEL = "qwen3:4b"

# (label, resume file, job file, what we expect)
PAIRS = [
    ("backend-strong", "data/resumes/resume_backend.txt", "data/jobs/job_python_backend.txt",
     "strong match (Python/SQL/Docker overlap)"),
    ("frontend-strong", "data/resumes/resume_frontend.txt", "data/jobs/job_fullstack.txt",
     "strong match (React/TS overlap)"),
    ("frontend-vs-backend", "data/resumes/resume_frontend.txt", "data/jobs/job_python_backend.txt",
     "weak match (missing SQL/Docker)"),
    ("backend-vs-fullstack", "data/resumes/resume_backend.txt", "data/jobs/job_fullstack.txt",
     "medium match (missing React/TS)"),
    ("baseline", "samples/sample_resume.txt", "samples/sample_job.txt",
     "strong match (generalist vs web intern)"),
]


def main():
    fallback_only = "--fallback" in sys.argv
    results = []
    print(f"{'pair':22} {'score':6} {'llm':4} {'time':>7}  matched/missing")
    for label, resume_file, job_file, expect in PAIRS:
        resume = Path(resume_file).read_text()
        job = Path(job_file).read_text()
        start = time.time()
        if fallback_only:
            # Force the keyword path by naming a model that cannot exist.
            r = analyze_resume(resume, job, model="no-such-model-xyz")
        else:
            r = analyze_resume(resume, job, model=MODEL)
        elapsed = round(time.time() - start, 1)
        row = {
            "pair": label,
            "resume": resume_file,
            "job": job_file,
            "expectation": expect,
            "match_score": r["match_score"],
            "llm_used": r["llm_used"],
            "seconds": elapsed,
            "matching_skills": r["matching_skills"],
            "missing_skills": r["missing_skills"],
            "overall": r["overall"],
        }
        results.append(row)
        print(f"{label:22} {r['match_score']:<6} {str(r['llm_used']):4} "
              f"{elapsed:>6}s  {len(r['matching_skills'])}/{len(r['missing_skills'])}")

    out = Path("eval/results.json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=2))
    print(f"\nSaved {len(results)} results to {out}")


if __name__ == "__main__":
    main()
