# Individual Contribution Statement — Member 3 (Evaluation and Advanced Features)
[DRAFT — Member 3: replace this header with your name + UB ID, and adjust any
line that does not match what you personally did.]

## What I implemented

- Specified and verified the Option B improvement assistant: section picker,
  rewrite grounded only in resume facts, and the rule that missing requirements
  must be reported, not invented.
- Built the test corpus: the `data/` library (2,484 public LiveCareer resume
  examples with emails/phones redacted via `data/import_resume_library.py`,
  plus 8 trimmed public internship postings with sources in `data/README.md`).
- Rewrote `eval/test_pairs.py` around the library (5 resume/job pairs) and ran
  the evaluation; wrote up the findings in `eval/EVAL.md` and report sections
  7–9, including two concrete failure cases (flat scores, dirty JSON).

## What I learned about LLM applications

Evaluation is where LLM demos meet reality: our skill matching was accurate in
every run, yet the headline score was nearly constant across strong and weak
fits. A test set with known expectations is the only thing that catches that —
reading one good-looking output tells you nothing about the system's reliability.

## One technical challenge

[Describe yours — e.g. building the import/redaction script, picking pairs with
known-different expectations, or judging whether an output counts as a
hallucination. One or two honest sentences are enough.]
