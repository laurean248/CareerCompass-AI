import base64
import os
from modules.llm import _call_model

MAX_BYTES = 15 * 1024 * 1024  # inline audio limit, kept safely under 20 MB

PROMPT = (
    "Transcribe this audio exactly as spoken. Keep filler words out only if "
    "they are clearly accidental. Return ONLY the transcript text, with no "
    "preface and no quotes. If there is no speech, return exactly: "
    "[no speech detected]"
)


def transcribe_audio(path: str, mime_type: str = "audio/wav") -> str:
    if not os.path.exists(path):
        raise RuntimeError("Audio file not found. Record your answer again.")
    size = os.path.getsize(path)
    if size > MAX_BYTES:
        raise RuntimeError("Recording is too long. Keep answers under about 2 minutes.")

    key = os.getenv("LLM_API_KEY")
    models = [m for m in (os.getenv("LLM_MODEL"), os.getenv("LLM_FALLBACK_MODEL")) if m]
    if not key or not models:
        raise RuntimeError("LLM_API_KEY or LLM_MODEL is missing from .env")

    with open(path, "rb") as f:
        audio_b64 = base64.b64encode(f.read()).decode("ascii")

    payload = {
        "contents": [{
            "role": "user",
            "parts": [
                {"text": PROMPT},
                {"inlineData": {"mimeType": mime_type, "data": audio_b64}},
            ],
        }],
        "generationConfig": {"maxOutputTokens": 4096},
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
        raise RuntimeError(f"API error {resp.status_code} on {used}: {resp.text[:200]}")

    data = resp.json()
    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"No transcript returned. Details: {str(data)[:300]}")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    if not text:
        raise RuntimeError("The model returned an empty transcript. Try recording again.")
    return text