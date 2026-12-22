from modules.llm import call_llm_json

SYSTEM_PROMPT = (
    "You are an experienced technical interviewer. Write realistic interview "
    "questions for the given role. Respond with ONLY valid JSON, no markdown "
    "fences and no extra text."
)

SCHEMA_HINT = """Return JSON in exactly this shape:
{
  "questions": [
    {
      "skill": "skill name from the lists above, or General",
      "difficulty": "Easy|Medium|Hard",
      "type": "Technical|Behavioral|Situational",
      "question": "the interview question",
      "key_points": ["point a strong answer covers", "..."]
    }
  ]
}
Rules: write exactly the requested number of questions, mix difficulties,
focus most questions on the candidate's biggest gaps, include at least one
question about a strength from their resume (project or experience based),
and include one behavioral or situational question. Give 3 to 4 short
key_points per question. Keep every field short."""


def build_prompt(role, job_skills, gaps, resume_skills, n, difficulties):
    required = [s["skill"] for s in job_skills if s.get("importance") == "Required"]
    preferred = [s["skill"] for s in job_skills if s.get("importance") != "Required"]
    gap_names = [g["skill"] for g in gaps[:8]]
    strengths = [s["skill"] for s in sorted(
        resume_skills, key=lambda s: -s.get("level", 1))[:6]]

    return (
        f"Target role: {role or 'Not specified'}\n"
        f"Required skills: {', '.join(required) or 'none listed'}\n"
        f"Preferred skills: {', '.join(preferred) or 'none listed'}\n"
        f"Candidate's biggest gaps (highest priority first): {', '.join(gap_names) or 'none'}\n"
        f"Candidate's strongest skills: {', '.join(strengths) or 'none'}\n"
        f"Allowed difficulties: {', '.join(difficulties)}\n"
        f"Number of questions: {n}\n\n" + SCHEMA_HINT
    )


def generate_questions(role, job_skills, gaps, resume_skills, n=6,
                       difficulties=("Easy", "Medium", "Hard")) -> list[dict]:
    prompt = build_prompt(role, job_skills or [], gaps or [],
                          resume_skills or [], n, list(difficulties))
    data = call_llm_json(SYSTEM_PROMPT, prompt, max_tokens=4096)

    out = []
    for q in data.get("questions", []):
        question = str(q.get("question", "")).strip()
        if not question:
            continue
        diff = q.get("difficulty") if q.get("difficulty") in ("Easy", "Medium", "Hard") else "Medium"
        qtype = q.get("type") if q.get("type") in ("Technical", "Behavioral", "Situational") else "Technical"
        points = [str(p).strip() for p in q.get("key_points", []) if str(p).strip()]
        out.append({
            "skill": q.get("skill") or "General",
            "difficulty": diff,
            "type": qtype,
            "question": question,
            "key_points": "|".join(points),
            "points": points,
            "source": "AI",
        })
    if not out:
        raise RuntimeError("The model returned no usable questions. Try again.")
    return out[:n]