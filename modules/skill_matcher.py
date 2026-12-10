import os
import re
import numpy as np
import pandas as pd
from modules.skill_extractor import load_skills

REL_PATH = os.path.join("data", "skill_relations.csv")


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9+#.]+", text.lower())


def _build_vectors(df: pd.DataFrame):
    """TF-IDF vector per skill, built from its name, aliases and category."""
    docs = {}
    for _, r in df.iterrows():
        words = (
            _tokens(r["skill"])
            + _tokens(r["aliases"].replace("|", " "))
            + _tokens(r["category"]) * 2
        )
        docs[r["skill"]] = words

    names = list(docs)
    vocab = {w: i for i, w in enumerate(sorted({w for ws in docs.values() for w in ws}))}
    tf = np.zeros((len(names), len(vocab)))
    for i, n in enumerate(names):
        for w in docs[n]:
            tf[i, vocab[w]] += 1

    doc_freq = (tf > 0).sum(axis=0)
    idf = np.log((1 + len(names)) / (1 + doc_freq)) + 1
    mat = tf * idf
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1
    return names, mat / norms  # rows are unit vectors


def _load_relations() -> dict:
    rel = {}
    if os.path.exists(REL_PATH):
        for _, r in pd.read_csv(REL_PATH).iterrows():
            rel[frozenset((r["skill_a"], r["skill_b"]))] = float(r["score"])
    return rel


class SkillMatcher:
    def __init__(self):
        df = load_skills()
        self.names, self.vectors = _build_vectors(df)
        self.index = {n: i for i, n in enumerate(self.names)}
        self.relations = _load_relations()
        # cosine similarity of every skill against every other skill
        self.cosine = self.vectors @ self.vectors.T

    def similarity(self, a: str, b: str) -> float:
        if a == b:
            return 1.0
        lexical = 0.6 * float(self.cosine[self.index[a], self.index[b]])
        return max(lexical, self.relations.get(frozenset((a, b)), 0.0))


def match_skills(resume_skills, job_skills, strong=0.85, partial=0.5):
    """For each job skill, find the closest resume skill and label the match."""
    matcher = SkillMatcher()
    have = [s["skill"] for s in resume_skills]
    results = []
    for js in job_skills:
        need = js["skill"]
        best, best_score = None, 0.0
        for h in have:
            score = matcher.similarity(need, h)
            if score > best_score:
                best, best_score = h, score
        if best_score >= strong:
            status = "Matched"
        elif best_score >= partial:
            status = "Partial"
        else:
            status = "Missing"
        results.append({
            "job_skill": need,
            "importance": js.get("importance", ""),
            "closest_resume_skill": best if status != "Missing" else "",
            "similarity": round(best_score, 2),
            "status": status,
        })
    return results