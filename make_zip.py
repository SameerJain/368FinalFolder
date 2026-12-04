"""Build the UBLearns source-code ZIP (Deliverable 1).

Usage: python make_zip.py  ->  submission/source_code.zip

Includes all Python source, templates, CSS, prompts (in reviewer.py),
config, sample resumes/jobs, and eval files. Excludes .git, caches, the
16 MB full resume library (a 30-record sample is included instead — the
full library regenerates with data/import_resume_library.py), and the
generated report.pdf (submitted separately).
"""

import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "submission" / "source_code.zip"

# Exact files and folders to include, relative to repo root.
INCLUDE = [
    "app.py", "reviewer.py", "file_reader.py", "check_setup.py",
    "make_pdf.py", "make_zip.py", "requirements.txt", "README.md",
    "report.md", "contribution_role1.md", "contribution_member2.md",
    "contribution_member3.md", "templates", "static", "samples",
    "data/jobs", "data/README.md", "data/import_resume_library.py",
    "eval/test_pairs.py", "eval/EVAL.md", "eval/results.json",
]

SKIP_DIRS = {"__pycache__"}


def main():
    OUT.parent.mkdir(exist_ok=True)
    names = []
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in INCLUDE:
            path = ROOT / rel
            if path.is_file():
                z.write(path, rel)
                names.append(rel)
            elif path.is_dir():
                for child in sorted(path.rglob("*")):
                    if child.is_file() and not (SKIP_DIRS & set(child.parts)):
                        z.write(child, str(child.relative_to(ROOT)))
                        names.append(str(child.relative_to(ROOT)))
        # 30-record sample of the resume library (full file is ~16 MB).
        big = ROOT / "data/resumes/resumes.jsonl"
        if big.exists():
            with big.open(encoding="utf-8") as f:
                sample = "".join(
                    json.dumps({k: json.loads(line)[k] for k in ("id", "category", "resume_text")})
                    + "\n"
                    for _, line in zip(range(30), f)
                )
            z.writestr("data/resumes/resumes_sample_30.jsonl", sample)
            names.append("data/resumes/resumes_sample_30.jsonl (sample)")
    size_mb = OUT.stat().st_size / 1e6
    print(f"Wrote {OUT} ({len(names)} files, {size_mb:.1f} MB)")


if __name__ == "__main__":
    main()
