import re
from modules.skill_extractor import load_skills, _build_patterns

SECTION_PATTERNS = {
    "skills": r"(technical\s+)?skills|technologies|tools",
    "experience": r"(work\s+)?experience|employment|work history|internships?",
    "projects": r"(personal\s+|academic\s+)?projects?",
    "certifications": r"certifications?|courses|licenses",
    "education": r"education|academics",
}
SECTION_REGEX = {
    name: re.compile(rf"^\W*(?:{pat})\W*$", re.IGNORECASE)
    for name, pat in SECTION_PATTERNS.items()
}

YEARS = re.compile(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)", re.IGNORECASE)
STRONG = re.compile(r"expert|advanced|proficient|strong|extensive|hands-on|deep", re.IGNORECASE)
WEAK = re.compile(r"basic|familiar|beginner|learning|exposure|fundamentals|aware", re.IGNORECASE)

LABELS = {0: "None", 1: "Awareness", 2: "Beginner",
          3: "Intermediate", 4: "Advanced", 5: "Expert"}


def split_sections(text: str) -> dict[str, str]:
    """Split resume text into sections using short heading lines."""
    sections = {"other": []}
    current = "other"
    for line in text.splitlines():
        stripped = line.strip()
        if 0 < len(stripped) < 40:
            for name, rx in SECTION_REGEX.items():
                if rx.match(stripped):
                    current = name
                    sections.setdefault(current, [])
                    break
            else:
                sections[current].append(line)
            continue
        sections[current].append(line)
    return {k: "\n".join(v) for k, v in sections.items()}


def _score_skill(regex, text: str, sections: dict[str, str]):
    matches = list(regex.finditer(text))
    if not matches:
        return None

    score = 1.0
    evidence = []

    n = len(matches)
    if n >= 4:
        score += 1.0
        evidence.append(f"{n} mentions")
    elif n >= 2:
        score += 0.5
        evidence.append(f"{n} mentions")

    for section, bonus in (("experience", 1.5), ("projects", 1.0),
                           ("certifications", 0.5), ("skills", 0.5)):
        if section in sections and regex.search(sections[section]):
            score += bonus
            evidence.append(f"in {section}")

    max_years, strong, weak = 0.0, False, False
    for m in matches:
        window = text[max(0, m.start() - 50): m.end() + 50]
        for y in YEARS.findall(window):
            max_years = max(max_years, float(y))
        strong = strong or bool(STRONG.search(window))
        weak = weak or bool(WEAK.search(window))

    if max_years:
        score += min(max_years, 4) * 0.5
        evidence.append(f"{max_years:g} years stated")
    if strong:
        score += 0.5
        evidence.append("strong wording")
    if weak:
        score = min(score, 2.0)
        evidence.append("basic wording (capped)")

    level = max(1, min(5, int(score + 0.5)))
    return level, n, evidence


def estimate_proficiency(text: str) -> list[dict]:
    df = load_skills()
    sections = split_sections(text)
    results = []
    for skill, category, regex in _build_patterns(df):
        scored = _score_skill(regex, text, sections)
        if scored:
            level, mentions, evidence = scored
            results.append({
                "skill": skill,
                "category": category,
                "mentions": mentions,
                "level": level,
                "label": LABELS[level],
                "evidence": ", ".join(evidence) or "mentioned once",
            })
    return sorted(results, key=lambda r: (-r["level"], r["skill"]))