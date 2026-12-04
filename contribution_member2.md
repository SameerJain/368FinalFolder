# Individual Contribution Statement — Member 2 (LLM Integration and Prompt Engineering)
[DRAFT — Member 2: replace this header with your name + UB ID, and adjust any
line that does not match what you personally did.]

## What I implemented

- Set up the local LLM: installed Ollama, pulled `qwen3:4b`, and verified
  `http://localhost:11434` answers (see `python check_setup.py`).
- Implemented Python-to-LLM communication in `reviewer.py`: one POST helper
  (`_call_ollama_json`) with JSON mode and chain-of-thought disabled, used by
  both the review and the Option B rewrite.
- Designed the prompts: role + task + both texts + exact JSON keys, the
  use-only-resume-facts rule, the brevity rule (3–4 sentences), and the
  anti-invention rule for Option B.
- Implemented structured responses: JSON parsing, code-fence stripping, missing-key
  defaults, and the 0–100 score clamp, with keyword fallback when Ollama is down.

## What I learned about LLM applications

Small local models hedge: ours scored four different resume/job pairs an
identical 65, so the number carries almost no signal and the skill lists do the
real work. I also learned JSON mode is a format promise, not a correctness
promise — the model twice returned an integer inside a string list, which is why
LLM output needs field-by-field validation before display.

## One technical challenge

The qwen3 thinking model took over 120 seconds per review and tripped the HTTP
timeout with no useful error (the fallback silently hid it). Diagnosed with a
minimal prompt, then disabled chain-of-thought for these structured tasks and
raised the timeout. Reviews now complete in about two minutes.
[Adjust times/details to your own experience.]
