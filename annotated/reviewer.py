"""Turn a resume + job description into a structured review.

Role 1 owns this file's SHAPE (what goes in, what comes out).
Member 2 (LLM integration) owns the inside of `ask_ollama()`.

Right now there is no LLM call yet, so `analyze_resume()` uses a
simple keyword comparison as a stand-in. The app works end to end
today, and Member 2 can swap in the real Ollama call later without
touching app.py or the templates.
"""

# HOW TO READ THIS FILE (study guide):
# - COMMON_SKILLS + find_skills: the no-LLM fallback. Plain substring
#   matching with word boundaries so "java" never matches "javascript".
# - keyword_score: the fallback's 0-100 number. It is just a fraction
#   (matched / listed), which is why the report says it carries no signal.
# - _call_ollama_json: the ONLY place that touches the network. One POST
#   of {"model", "prompt", ...} to Ollama, JSON reply parsed back.
#   "think": False matters: qwen3 reasons for minutes before answering,
#   which tripped the old 120-second timeout. Raises on ANY failure so
#   callers can fall back instead of crashing the page.
# - ask_ollama: builds the review prompt (role + task + exact JSON keys +
#   anti-invention rules), sends it, then VALIDATES the reply: fills
#   missing keys, drops non-string list items (the model once returned
#   a bare 1), removes skills listed as both matching and missing,
#   clamps the score to 0-100.
# - analyze_resume: tries the LLM, falls back to keywords on any error.
#   The template only sees the returned dict plus llm_used True/False.
# - improve_section (Option B): same pattern, different prompt. The key
#   line is "say so in why instead of inventing it" — a rewrite that
#   adds fake experience is worse than no rewrite.

import json
import re
import urllib.request

# A small list of common skills. We check which ones appear in both
# the resume and the job post. This is only a placeholder until the
# LLM comparison lands.
COMMON_SKILLS = [
    "python", "java", "javascript", "typescript", "sql", "html", "css",
    "react", "react native", "flask", "fastapi", "node", "git", "linux",
    "docker", "aws", "pytorch", "scikit-learn", "pandas", "numpy",
    "excel", "power bi", "tableau",
    "machine learning", "data analysis", "communication",
    "teamwork", "project management",
]


def find_skills(text):
    """Return the skills from COMMON_SKILLS mentioned in `text`."""
    text = text.lower()
    found = []
    for skill in COMMON_SKILLS:
        # \\b means "word boundary" so "java" does not match "javascript".
        if re.search(r"\b" + re.escape(skill) + r"\b", text):
            found.append(skill)
    return found


def keyword_score(resume_skills, job_skills):
    """Rough 0-100 score: what share of the job's skills are on the resume.

    This is NOT a real probability of getting hired. It only counts
    keyword overlap, so it misses wording differences, experience depth,
    and everything else a hiring manager cares about. The results page
    shows this same warning to the user.
    """
    if not job_skills:
        return 50  # No listed skills to compare against, so say "average".
    matched = [s for s in job_skills if s in resume_skills]
    return round(100 * len(matched) / len(job_skills))


def _call_ollama_json(model, prompt, timeout=600):
    """POST a prompt to Ollama and parse the reply as JSON.

    Shared by the review and the improvement assistant so the
    connection code lives in one place. Raises on any failure
    (Ollama down, bad model name, non-JSON reply) so callers
    can fall back to the non-LLM version.

    Timeout is generous (10 min): longer resume/job pairs take a
    4b local model a few minutes to answer.
    """
    # stream=false means one full reply instead of chunks.
    # (Streaming sends the answer token-by-token as it is generated; we ask
    # for the whole thing at once because we need complete JSON, not a
    # typewriter effect.)
    # format="json" tells Ollama to return valid JSON.
    # think=false skips chain-of-thought (qwen3 thinks for minutes
    # otherwise); we only need the final structured answer.
    # .encode("utf-8"): HTTP sends bytes, not str, so the JSON string is
    # encoded first. The reply path mirrors it: read bytes -> decode to
    # str -> json.loads to a dict, then ["response"] grabs Ollama's answer
    # text out of its wrapper object (which also carries timing info).
    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "think": False,
    }).encode("utf-8")
    req = urllib.request.Request(
        "http://localhost:11434/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as reply:
        raw = json.loads(reply.read().decode("utf-8"))["response"]

    # Strip code fences in case the model wraps the JSON in them.
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-z]*\n?", "", cleaned)
        cleaned = re.sub(r"\n?```$", "", cleaned)
    return json.loads(cleaned)


def _string_list(data, key):
    value = data.get(key, [])
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def ask_ollama(resume_text, job_text, model="qwen3:4b"):
    """Ask the local LLM (via Ollama) for a structured resume review.

    Member 2 owns prompt quality from here on. The shape is fixed:
    returns a dict with the same keys `analyze_resume()` returns.

    How it works: POST a prompt to http://localhost:11434/api/generate
    (Ollama must be running — `ollama serve` — with the model pulled,
    e.g. `ollama pull qwen3:4b`). We ask for JSON only and parse it.
    Raises on any failure so the caller can fall back to keywords.
    """
    # The prompt: role + task + the two texts + exact JSON shape.
    # Kept short on purpose; Member 2 can tune wording and add examples.
    prompt = (
        "You are a resume reviewer helping a student improve their resume.\n"
        "Compare the RESUME to the JOB DESCRIPTION below.\n"
        "Reply with JSON ONLY, no other text, using exactly these keys:\n"
        '{"overall": "...", "matching_skills": [...], "missing_skills": [...], '
        '"experience": "...", "recommendations": [...], "keywords": [...], '
        '"match_score": 0-100}\n'
        "Rules: base everything ONLY on the resume text given. "
        "Do not invent jobs, skills, or experience. "
        "Keep overall to 3-4 sentences and experience to 1-2 sentences. "
        "match_score is a rough fit estimate, not a hiring probability.\n"
        f"\nRESUME:\n{resume_text}\n"
        f"\nJOB DESCRIPTION:\n{job_text}\n"
    )

    # One POST to Ollama, then fill any missing keys.
    data = _call_ollama_json(model, prompt)

    # VALIDATE, don't trust. This block exists because of a real test failure:
    # the model once returned a bare 1 inside a skill list (valid JSON, wrong
    # type) and the page rendered a stray "1" bullet. So: force text fields to
    # str, force skill fields through _string_list (drops non-strings), delete
    # any skill claimed as BOTH matching and missing (case-insensitive set
    # intersection — a model contradiction helps nobody), and clamp the score
    # into 0-100 (int() can throw on words like "high", hence try/except).
    # Lesson for the report: "JSON mode" guarantees syntax, never semantics.
    # Fill any missing keys and keep the score in range.
    for key in ("overall", "experience"):
        if not isinstance(data.get(key), str):
            data[key] = ""
    for key in ("matching_skills", "missing_skills", "recommendations", "keywords"):
        data[key] = _string_list(data, key)
    conflicts = {skill.casefold() for skill in data["matching_skills"]} & {
        skill.casefold() for skill in data["missing_skills"]
    }
    for key in ("matching_skills", "missing_skills"):
        data[key] = [skill for skill in data[key] if skill.casefold() not in conflicts]
    try:
        data["match_score"] = max(0, min(100, int(data.get("match_score", 50))))
    except (TypeError, ValueError):
        data["match_score"] = 50
    data["score_note"] = (
        "LLM estimate of resume-to-job fit, not a validated hiring probability. "
        "Local models can hallucinate; check claims against the resume text."
    )
    return data


def analyze_resume(resume_text, job_text, model="qwen3:4b"):
    """Compare a resume to a job post. Returns a dict the template shows.

    Tries the local LLM first (Ollama must be running). If that fails —
    Ollama down, wrong model name, bad JSON — falls back to keyword
    matching so the UI still works for demos and testing.
    """
    # Step 1: try the real LLM. Anything going wrong means "fall back".
    try:
        result = ask_ollama(resume_text, job_text, model=model)
        if result:
            result["llm_used"] = True
            return result
    except Exception:
        pass  # Ollama not running, wrong model name, bad JSON, etc.

    # Step 2: fallback — plain keyword comparison, no LLM needed.
    resume_skills = find_skills(resume_text)
    job_skills = find_skills(job_text)
    matched = [s for s in job_skills if s in resume_skills]
    missing = [s for s in job_skills if s not in resume_skills]

    return {
        "overall": (
            "Keyword-based draft review (LLM not connected yet). "
            f"Found {len(matched)} of {len(job_skills)} job skills on the resume."
        ),
        "matching_skills": matched,
        "missing_skills": missing,
        "experience": (
            "LLM summary goes here (Member 2). For now, check the resume text "
            "above for relevant work experience and projects by hand."
        ),
        "recommendations": [
            f"Add or highlight: {skill}" for skill in missing
        ] or ["Resume already mentions the listed job skills."],
        "keywords": missing,
        "match_score": keyword_score(resume_skills, job_skills),
        "score_note": (
            "Rough keyword-overlap score only, not a hiring probability. "
            "It ignores phrasing, depth of experience, and job fit."
        ),
        "llm_used": False,
    }


# Resume sections the improvement assistant (Option B) can rewrite.
SECTIONS = ["Summary", "Work Experience", "Projects", "Skills", "Whole Resume"]


def improve_section(section, resume_text, job_text, model="qwen3:4b"):
    """Rewrite one resume section to fit the job better (Option B).

    Returns a dict with `improved` (rewritten text), `why` (what changed
    and why), and `keywords` (job words worked in). The prompt forbids
    inventing experience: rewording only, new facts must come from the
    resume text given. Without an LLM, returns an honest fallback that
    says so instead of fake suggestions.
    """
    section_text = section if section in SECTIONS else "Whole Resume"

    try:
        prompt = (
            "You are a resume writing helper for a student.\n"
            f"Rewrite the {section_text} part of the RESUME below so it fits "
            "the JOB DESCRIPTION better.\n"
            "Reply with JSON ONLY, no other text, using exactly these keys:\n"
            '{"improved": "...", "why": "...", "keywords": [...]}\n'
            "Strict rules: use ONLY facts already in the resume. "
            "Do NOT add jobs, skills, numbers, or results the resume does not state. "
            "You may reword, reorder, and use job keywords that truthfully apply. "
            "If a job requirement is missing from the resume, say so in "
            '"why" instead of inventing it.\n'
            f"\nRESUME:\n{resume_text}\n"
            f"\nJOB DESCRIPTION:\n{job_text}\n"
        )
        data = _call_ollama_json(model, prompt)
        for key in ("improved", "why"):
            if not isinstance(data.get(key), str):
                data[key] = ""
        data["keywords"] = _string_list(data, "keywords")
        data["llm_used"] = True
        data["section"] = section_text
        return data
    except Exception:
        pass  # Same fallback deal as analyze_resume: Ollama down etc.

    return {
        "improved": "",
        "why": (
            "LLM not connected, so no rewrite was made. Start Ollama "
            "(`ollama serve` + `ollama pull qwen3:4b`) and try again. "
            "Nothing here is invented — that is the point."
        ),
        "keywords": [s for s in find_skills(job_text) if s not in find_skills(resume_text)],
        "llm_used": False,
        "section": section_text,
    }
