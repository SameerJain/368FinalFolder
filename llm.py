"""Talk to the local LLM through Ollama.

Ollama runs on this machine and serves models over a small HTTP API on
port 11434. The app only needs two calls: list the pulled models, and
send a prompt and get JSON back. Uses only the standard library.
"""

import json
import urllib.request

# 4B parameters, about 2.5 GB, runs on a laptop. Change it here to switch models.
DEFAULT_MODEL = "qwen3:4b"
OLLAMA_URL = "http://localhost:11434"


def list_models(timeout=5):
    """Return the names of the models pulled into Ollama, like ["qwen3:4b"].

    Raises urllib.error.URLError if Ollama isn't running.
    """
    with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=timeout) as reply:
        return [m["name"] for m in json.loads(reply.read().decode("utf-8"))["models"]]


def generate_json(model, system, prompt, schema, timeout=600):
    """Send one prompt to the model and return its reply parsed as JSON.

    `schema` is a JSON schema. Ollama only lets the model write output that
    fits it. Raises urllib.error.HTTPError (404 means the model isn't pulled),
    urllib.error.URLError (Ollama isn't running), TimeoutError, or ValueError
    (the reply wasn't JSON).
    """
    body = json.dumps({
        "model": model,
        "system": system,
        # Browsers send pasted text with \r\n, files usually have \n. In our tests
        # that difference alone moved a score from 60 to 75, so use one style.
        "prompt": prompt.replace("\r\n", "\n"),
        "stream": False,
        "format": schema,
        # qwen3 "thinks" for minutes before answering unless this is off.
        "think": False,
        # Keep the model in memory between reviews; reloading it can take minutes on a laptop.
        "keep_alive": "30m",
        "options": {
            # Same input, same answer: makes runs comparable when testing.
            "temperature": 0,
            # Room for a long resume + job post; a smaller window silently drops the start of the prompt.
            "num_ctx": 8192,
        },
    }).encode("utf-8")
    request = urllib.request.Request(
        f"{OLLAMA_URL}/api/generate", data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        raw = json.loads(reply.read().decode("utf-8"))["response"]
    return json.loads(raw)
