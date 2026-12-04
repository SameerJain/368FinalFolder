# Individual Contribution Statement — Role 1 (Frontend and Application Development)
[Your name + UB ID here]

## What I implemented

- The full Flask front end: input form, results display, and page styling
  (`app.py`, `templates/`, `static/style.css`), modeled on the minilab structure.
- Resume/job input handling: pasted text plus .txt/.pdf/.docx uploads
  (`file_reader.py`), and the in-repo sample library with its picker
  (`data/`, `POST /load-sample`).
- `check_setup.py`, so teammates can verify their Python, packages, Ollama,
  and model in one command.
- The `eval/test_pairs.py` harness and the synthetic resume set used in testing.
- Integration: review flow, Option B rewrite flow, and the keyword fallback that
  keeps the app alive when Ollama is down.

## What I learned about LLM applications

A local model is honest but slow and noncommittal: ours took ~2 minutes per
review and scored four different pairs an identical 65. The useful output was
the skill lists, not the number. I also learned that "JSON mode" is a promise,
not a guarantee — the model twice returned an integer inside a string list, so
LLM output needs validation like any other untrusted input.

## One technical challenge

The first end-to-end LLM call timed out at 120 seconds with no error detail
(the fallback hid the cause). I reproduced it with a minimal prompt, confirmed
the API itself was fine, and realized the qwen3 thinking model reasons at length
before answering. Fix: disable chain-of-thought for these structured tasks
(`"think": false`) and raise the timeout for long inputs. Reviews then completed
in about two minutes.
