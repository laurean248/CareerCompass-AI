import re
from modules.skill_extractor import extract_skills, load_skills

PREFERRED_HINTS = re.compile(
    r"preferred|nice to have|good to have|bonus|a plus|desirable|optional",
    re.IGNORECASE,
)
REQUIRED_HINTS = re.compile(
    r"requirement|required|must have|qualification|responsibilit|what you.ll need",
    re.IGNORECASE,
)


def analyze_job(text: str) -> list[dict]:
    """Return the skills in a job description, each tagged required/preferred."""
    df = load_skills()
    required_lines, preferred_lines = [], []
    mode = "required"

    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        is_short = len(line) < 60  # short lines are likely section headings
        if is_short and PREFERRED_HINTS.search(line):
            mode = "preferred"
            continue
        if is_short and REQUIRED_HINTS.search(line):
            mode = "required"
            continue
        # a long line can still say "preferred" for itself
        if PREFERRED_HINTS.search(line):
            preferred_lines.append(line)
        elif mode == "preferred":
            preferred_lines.append(line)
        else:
            required_lines.append(line)

    required = extract_skills("\n".join(required_lines), df)
    required_names = {s["skill"] for s in required}
    preferred = [
        s for s in extract_skills("\n".join(preferred_lines), df)
        if s["skill"] not in required_names
    ]

    for s in required:
        s["importance"] = "Required"
    for s in preferred:
        s["importance"] = "Preferred"
    return required + preferred