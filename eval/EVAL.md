# Testing and evaluation (Member 3 input — runs + findings to date)

How to reproduce: `python eval/test_pairs.py` (real LLM) or
`python eval/test_pairs.py --fallback` (keyword path, fast).
Full per-pair output: `eval/results.json`. Model: `qwen3:4b` via Ollama,
thinking disabled, JSON mode. Each review took 114–142 s.

## Results (real LLM, December 2026)

| Pair | Resume vs job | Expected | Score | Skills found/missing | Text verdict |
|---|---|---|---|---|---|
| backend-strong | backend student vs Python backend intern | strong | 65 | 10 / 9 | Fair: names Python/SQL/Docker fit, flags missing TS/K8s/AWS |
| frontend-strong | frontend student vs full-stack intern | strong | 65 | 9 / 4 | Fair: credits React/TS, flags missing Python/SQL/AI |
| frontend-vs-backend | frontend student vs Python backend intern | weak | 65 | 9 / 8 | Half-right: missing list correct (Python/SQL/AWS), but text calls it "aligned with backend development" |
| backend-vs-fullstack | backend student vs full-stack intern | medium | 65 | 8 / 3 | Fair: flags missing React/TS/AI agents |
| baseline | generalist vs web intern | strong | 75 | 8 / 4 | Fair: notes help-desk experience is not dev experience |

## Answers to the five required questions

1. **Matching skills?** Yes — all 5 runs list skills genuinely present in both texts.
2. **Missing qualifications?** Yes — each missing list matches the job text (spot-checked).
3. **Relevant recommendations?** Yes for skill gaps; generic for experience gaps.
4. **Fabricated information?** No invented jobs or skills in these 5 runs. One soft
   overstatement (pair 3's "aligned with backend development").
5. **Consistent on similar inputs?** Scores cluster at 65 regardless of fit (see below).

## Critical example 1: the score does not discriminate

`backend-strong` (10 skills match, direct stack overlap) and `frontend-vs-backend`
(no Python, SQL, Docker, or AWS on the resume at all) both scored **65**.
The number reflects "a plausible student resume" more than the actual fit, so it
must never be read as a hiring probability. The skill lists discriminate far
better than the score does.

## Critical example 2: dirty structured output

In 2 of 5 runs the model returned a bare integer `1` inside a skill list
(`missing_skills` in `backend-vs-fullstack`, `matching_skills` in baseline).
Valid JSON, wrong type — the page renders a stray "1". Lesson: validate the
model's JSON field-by-field (type-check lists, drop non-strings) instead of
trusting the schema. Fix is open.

## Limitations

- **Flat scores** (four 65s): the model hedges to the middle; score ≠ probability.
- **Slow**: ~2 min per review on a local 4b model; fine for a demo, not for volume.
- **Prompt-sensitive**: small wording changes move the text verdict more than the score.
- **Fallback is crude**: keyword overlap only (no synonyms, no weighting); honest but weak.
- **Long inputs cost time**: bigger resume/job pairs timed out at 120 s until the
  timeout was raised and chain-of-thought disabled.
