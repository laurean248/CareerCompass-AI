import os
import re
import pandas as pd

SKILLS_PATH = os.path.join("data", "skills.csv")


def load_skills(path: str = SKILLS_PATH) -> pd.DataFrame:
    return pd.read_csv(path).fillna("")


def _build_patterns(df: pd.DataFrame):
    """Return list of (skill, category, compiled_regex)."""
    patterns = []
    for _, row in df.iterrows():
        names = [row["skill"]]
        if row["aliases"]:
            names += [a.strip() for a in row["aliases"].split("|") if a.strip()]

        # longest first so "scikit learn" wins over shorter matches
        names.sort(key=len, reverse=True)
        alternatives = "|".join(re.escape(n) for n in names)
        
        # (?<!\w) and (?!\w) work better than \b for names like "C++" or "React.js"
        regex = re.compile(rf"(?<!\w)(?:{alternatives})(?!\w)", re.IGNORECASE)
        patterns.append((row["skill"], row["category"], regex))
    return patterns


def extract_skills(text: str, df: pd.DataFrame | None = None) -> list[dict]:
    if df is None:
        df = load_skills()
    found = []
    for skill, category, regex in _build_patterns(df):
        matches = regex.findall(text)
        if matches:
            found.append({
                "skill": skill,
                "category": category,
                "mentions": len(matches),
            })
    return sorted(found, key=lambda x: (-x["mentions"], x["skill"]))