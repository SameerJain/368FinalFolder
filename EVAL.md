# Evaluation

## Method

Run `python eval/test_pairs.py` for the local Ollama model or add `--fallback` for the keyword-only path. The harness records the model-used flag, score, elapsed seconds, matching and missing skills, and a short assessment for five resume/job pairs. The raw rows are in `eval/results.json`.

The score is a rough fit estimate. It is neither a probability of hiring nor a validated measure. The fallback checks a small fixed skill vocabulary; the LLM can vary between runs and may make mistakes.

## Latest run

The latest run's values are stored in `eval/results.json`. Check each row's `llm_used` value before interpreting it: `false` means that row is a keyword fallback result, even when the Ollama evaluation was requested. Scores and timing are kept per pair so fallback and model results are not presented as equivalent.

## Pair coverage

The five pairs cover a backend-oriented match, a frontend/full-stack match, a cross-role mismatch, a backend-to-full-stack comparison, and a fictional baseline pair. Expected descriptions are qualitative; the observed score and listed skills are the evidence to compare against them.
