import json
import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

SYSTEM_PROMPT = (
    "You are a career coach. Given a person's target role and their ordered "
    "skill gaps, write a practical learning roadmap. Respond with ONLY valid "
    "JSON, no markdown fences and no extra text."
)

SCHEMA_HINT = """Return JSON in exactly this shape:
{
  "summary": "2-3 sentence overview",
  "phases": [
    {
      "title": "Phase name",
      "weeks": "e.g. Weeks 1-2",
      "skills": ["skill names from the plan"],
      "goals": ["concrete goal", "..."],
      "assignments": [
        {"task": "specific hands-on task", "difficulty": "Easy|Medium|Hard", "deliverable": "what to produce"}
      ],
      "practice_project": "one small hands-on project",
      "milestone": "how the person knows they are done"
    }
  ],
  "final_tip": "one sentence"
}
Rules: keep the given skill order, group related skills into phases,
use 3 to 5 phases, include every skill from the plan, give 2 or 3
assignments per phase that escalate in difficulty, and size the weeks
to the study hours available. Keep every text field short."""


def build_prompt(role: str, plan: list[dict], hours_per_week: int) -> str:
    lines = []
    for p in plan:
        line = (
            f"{p['step']}. {p['skill']} | {p['importance']} | priority {p['priority']} "
            f"| current level {p.get('your_level', 0)} | target level {p.get('needed_level', 3)}"
        )
        if p.get("note"):
            line += f" | {p['note']}"
        lines.append(line)
    return (
        f"Target role: {role or 'Not specified'}\n"
        f"Study time available: {hours_per_week} hours per week\n\n"
        "Ordered skill gaps:\n" + "\n".join(lines) + "\n\n" + SCHEMA_HINT
    )


def _call_model(model: str, key: str, payload: dict):
    """Call one model, retrying briefly on overload or rate limit."""
    url = f"{API_BASE}/{model}:generateContent"
    headers = {"x-goog-api-key": key, "content-type": "application/json"}
    resp = None
    for attempt in range(3):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=60)
        except requests.exceptions.Timeout:
            resp = None
        if resp is not None and resp.status_code not in (429, 500, 503):
            return resp
        time.sleep(2 * (attempt + 1))
    return resp


def generate_roadmap(role: str, plan: list[dict], hours_per_week: int = 8) -> dict:
    key = os.getenv("LLM_API_KEY")
    models = [m for m in (os.getenv("LLM_MODEL"), os.getenv("LLM_FALLBACK_MODEL")) if m]
    if not key:
        raise RuntimeError("LLM_API_KEY is missing from .env")
    if not models:
        raise RuntimeError("LLM_MODEL is missing from .env")

    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [
            {"role": "user",
             "parts": [{"text": build_prompt(role, plan, hours_per_week)}]}
        ],
        "generationConfig": {
            "responseMimeType": "application/json",
            "maxOutputTokens": 6000,
        },
    }

    resp, used = None, None
    for model in models:
        resp = _call_model(model, key, payload)
        used = model
        if resp is not None and resp.status_code == 200:
            break
    if resp is None:
        raise RuntimeError("No response from Gemini. Check your internet and try again.")
    if resp.status_code != 200:
        raise RuntimeError(
            f"API error {resp.status_code} on {used}: {resp.text[:200]}. "
            "Google's servers may be busy; try again in a few minutes."
        )

    data = resp.json()
    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"No answer returned. Details: {str(data)[:300]}")

    cand = candidates[0]
    finish = cand.get("finishReason", "unknown")
    parts = (cand.get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()

    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        text = text[start:end + 1]

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        raise RuntimeError(
            f"Invalid JSON (finishReason: {finish}). Start of reply: {text[:200]!r}"
        )