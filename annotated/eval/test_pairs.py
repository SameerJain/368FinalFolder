"""Run five source-resume/job pairs and save the results.

Usage:
    python eval/test_pairs.py            # real LLM (slow, ~2 min per pair)
    python eval/test_pairs.py --fallback # keyword fallback only (fast)

Writes eval/results.json with every pair's score, skills, timing,
and whether the LLM was used. Member 3 uses this file for the report's
testing section. Prints a small table to the terminal as well.
"""

# HOW THIS FILE WORKS (study guide):
# sys.path.insert(0, ...): test_pairs lives in eval/, but analyze_resume
# lives one folder up. Python only imports from folders on its path, so we
# add the repo root first. (Running `python eval/test_pairs.py` from the root
# is required for the same reason: ROOT and the "eval/results.json" output
# path are all relative to where you stand, not where the script sits.)
# PAIRS: five (label, resume-ID, job-file, expectation) tuples. Expectations
# are human predictions written BEFORE running — the whole point is comparing
# them to the model's scores afterward (see eval/EVAL.md: four 45s + one 55).
# --fallback forces the keyword path by naming a model that cannot exist,
# which is a neat trick: no code branch needed, the normal "LLM failed"
# fallback just kicks in. time.time() around each call measures the ~2-minute
# local-LLM cost that the report's latency discussion is based on.

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from reviewer import analyze_resume

ROOT = Path(__file__).resolve().parent.parent
MODEL = "qwen3:4b"

# (label, resume ID, job file, what we expect)
PAIRS = [
    ("it-backend", "lc-0218", "data/jobs/job_python_backend.txt",
     "information technology resume vs. platform engineering internship"),
    ("engineering-fullstack", "lc-1691", "data/jobs/job_fullstack.txt",
     "engineering resume vs. full-stack internship"),
    ("finance-data", "lc-1476", "data/jobs/data_analyst_health.txt",
     "finance resume vs. data analyst internship"),
    ("teacher-software", "lc-0338", "data/jobs/fullstack_ai_edu.txt",
     "teacher resume vs. software engineering internship"),
    ("healthcare-data", "lc-0678", "data/jobs/data_analyst_media.txt",
     "healthcare resume vs. data analyst internship"),
]


def main():
    fallback_only = "--fallback" in sys.argv
    with (ROOT / "data/resumes/resumes.jsonl").open(encoding="utf-8") as source:
        resumes = {item["id"]: item for item in map(json.loads, source)}
    results = []
    print(f"{'pair':22} {'score':6} {'llm':4} {'time':>7}  matched/missing")
    for label, resume_file, job_file, expect in PAIRS:
        resume_record = resumes[resume_file]
        resume = resume_record["resume_text"]
        job = (ROOT / job_file).read_text(encoding="utf-8")
        start = time.time()
        if fallback_only:
            # Force the keyword path by naming a model that cannot exist.
            r = analyze_resume(resume, job, model="no-such-model-xyz")
        else:
            r = analyze_resume(resume, job, model=MODEL)
        elapsed = round(time.time() - start, 1)
        row = {
            "pair": label,
            "resume_id": resume_file,
            "resume_category": resume_record["category"],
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

    out = ROOT / "eval/results.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {len(results)} results to {out}")


if __name__ == "__main__":
    main()
