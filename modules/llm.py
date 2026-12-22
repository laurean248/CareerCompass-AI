import json
import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def _call_model(model: str, key: str, payload: dict):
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


def call_llm_json(system: str, prompt: str, max_tokens: int = 4096) -> dict:
    """Send a prompt to Gemini and return the parsed JSON object."""
    key = os.getenv("LLM_API_KEY")
    models = [m for m in (os.getenv("LLM_MODEL"), os.getenv("LLM_FALLBACK_MODEL")) if m]
    if not key:
        raise RuntimeError("LLM_API_KEY is missing from .env")
    if not models:
        raise RuntimeError("LLM_MODEL is missing from .env")

    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "maxOutputTokens": max_tokens,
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