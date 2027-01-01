"""AI judge: structured assessment of a submission after execution.

Adapted from the v1 ai_judge.py. The AI judge NEVER receives hidden
test-case input or expected output — only the problem statement, the
student's code, and the public verdict summary. If LLM_API_URL /
LLM_API_KEY are configured, an OpenAI-compatible chat endpoint is
called and its JSON is strictly validated; any failure (network, bad
JSON, out-of-range score) falls back to the local heuristic, so the
system always produces a verdict.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request

REQUIRED_KEYS = {"score", "hard_coded", "suspicious", "feedback"}

PROMPT = """You are assessing a student's programming submission.
Reply with ONLY a JSON object, no markdown, with exactly these keys:
{{"score": <0-100 number>, "hard_coded": <true/false>,
  "suspicious": <true/false>, "feedback": "<one or two sentences>"}}
Judge whether the code genuinely computes the answer from input or
hard-codes expected outputs, and overall quality for the problem.

Problem statement:
{statement}

Public verdict summary: {summary}

Student code:
{code}
"""


def validate_ai_response(data) -> dict:
    """Validate the structured JSON an LLM returns; raise on bad shape."""
    if not isinstance(data, dict):
        raise ValueError("AI response is not an object")
    missing = REQUIRED_KEYS - set(data)
    if missing:
        raise ValueError(f"AI response missing keys: {sorted(missing)}")
    score = float(data["score"])  # raises on non-numeric
    if not 0 <= score <= 100:
        raise ValueError("AI score out of range 0..100")
    if not isinstance(data["hard_coded"], bool) \
            or not isinstance(data["suspicious"], bool):
        raise ValueError("hard_coded/suspicious must be booleans")
    return {
        "score": round(score, 2),
        "hard_coded": data["hard_coded"],
        "suspicious": data["suspicious"],
        "feedback": str(data["feedback"])[:1000],
    }


def parse_llm_content(content: str) -> dict:
    """Extract and validate the JSON object from an LLM reply."""
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object in AI response")
    return validate_ai_response(json.loads(text[start:end + 1]))


def heuristic_assessment(code: str, verdict: str) -> dict:
    """Offline fallback with the same shape as the LLM response."""
    literals = re.findall(
        r"print\(\s*(?:['\"][^'\"]+['\"]|-?\d+(?:\.\d+)?)\s*\)", code)
    branches_on_input = len(re.findall(r"if\s+.*input|==\s*['\"]", code))
    reads_input = any(tok in code for tok in
                      ("input", "argv", "cin", "Scanner", "scanf",
                       "BufferedReader", "sys.stdin"))
    hard_coded = len(literals) >= 1 and not reads_input
    suspicious = hard_coded or branches_on_input >= 4
    score = 70.0
    if verdict == "Accepted":
        score = 85.0
    if hard_coded:
        score = 10.0
    elif suspicious:
        score = 40.0
    # No line-count/verbosity adjustment: a Phase 9 fairness audit found
    # compact correct code scored 60 vs 85 for verbose code. Style must
    # not change the assessment; only verdict and honesty signals do.
    feedback = (
        "Solution looks hard-coded: it prints fixed answers without "
        "reading input." if hard_coded else
        "Solution reads input and computes the answer; structure is "
        "reasonable for this problem." if verdict == "Accepted" else
        "Solution does not pass all cases yet; check edge cases and "
        "input handling.")
    result = validate_ai_response({
        "score": score, "hard_coded": hard_coded,
        "suspicious": suspicious, "feedback": feedback})
    result["source"] = "heuristic"
    return result


def _llm_assessment(code: str, statement: str, summary: str,
                    api_url: str, api_key: str, model: str) -> dict:
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": PROMPT.format(
            statement=statement[:4000], summary=summary,
            code=code[:8000])}],
        "temperature": 0,
    }).encode()
    req = urllib.request.Request(
        api_url, data=body, method="POST",
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode())
    content = payload["choices"][0]["message"]["content"]
    result = parse_llm_content(content)
    result["source"] = "llm"
    return result


def assess(code: str, problem_statement: str, verdict: str,
           public_summary: str = "") -> dict:
    """Return the structured AI assessment. Never sees hidden data."""
    api_url = os.environ.get("LLM_API_URL", "").strip()
    api_key = (os.environ.get("LLM_API_KEY", "")
               or os.environ.get("AI_API_KEY", "")).strip()
    if api_url and api_key:
        try:
            return _llm_assessment(
                code, problem_statement,
                public_summary or verdict, api_url, api_key,
                os.environ.get("LLM_MODEL", "gpt-4o-mini"))
        except Exception:
            pass  # fall through to heuristic; judging never blocks
    return heuristic_assessment(code, verdict)
