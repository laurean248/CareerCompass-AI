import os
from urllib.parse import quote_plus
import pandas as pd

RES_PATH = os.path.join("data", "resources.csv")


def _load() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    if os.path.exists(RES_PATH):
        for _, r in pd.read_csv(RES_PATH).fillna("").iterrows():
            out.setdefault(r["skill"], []).append(
                {"title": r["title"], "type": r["type"], "url": r["url"]}
            )
    return out


def get_resources(skill: str) -> list[dict]:
    """Curated links for a skill, or a search link if none are listed."""
    found = _load().get(skill)
    if found:
        return found
    q = quote_plus(f"learn {skill} tutorial for beginners")
    return [{
        "title": f"Search: learn {skill}",
        "type": "Search",
        "url": f"https://www.google.com/search?q={q}",
    }]