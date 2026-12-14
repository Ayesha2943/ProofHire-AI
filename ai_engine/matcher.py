"""Explainable hybrid score: S = 0.40M + 0.30K + 0.20E + 0.10P."""
import os
import re
from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ai_engine.github_analyzer import strength
from ai_engine.skills import extract_skills

WEIGHTS = {"similarity": 0.40, "mandatory": 0.30, "evidence": 0.20, "preferred": 0.10}
PREFERRED_MARKERS = re.compile(r"preferred|nice to have|good to have|bonus|a plus", re.I)
REQUIRED_MARKERS = re.compile(r"required|requirements|must have|mandatory", re.I)


def split_job_skills(job: str) -> tuple[list[str], list[str]]:
    """A heading or line with a 'preferred' marker switches the section."""
    required, preferred, section = [], [], "required"
    for line in job.splitlines():
        is_heading = len(line.split()) <= 4
        line_section = section
        if PREFERRED_MARKERS.search(line):
            line_section = "preferred"
        elif REQUIRED_MARKERS.search(line):
            line_section = "required"
        if is_heading:
            section = line_section
        (preferred if line_section == "preferred" else required).extend(extract_skills(line))
    return sorted(set(required)), sorted(set(preferred) - set(required))


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("all-MiniLM-L6-v2")


def similarity(a: str, b: str) -> tuple[float, str]:
    if os.getenv("USE_EMBEDDINGS") == "1":
        va, vb = _model().encode([a, b])
        return max(0.0, float(cosine_similarity([va], [vb])[0][0])), "MiniLM embeddings"
    matrix = TfidfVectorizer(stop_words="english").fit_transform([a, b])
    return float(cosine_similarity(matrix[0], matrix[1])[0][0]), "TF-IDF (word overlap)"


def match(resume: str, job: str, evidence: dict | None = None) -> dict:
    """evidence=None means GitHub was not analysed."""
    claimed = set(extract_skills(resume))
    required, preferred = split_job_skills(job)
    if not required and not preferred:
        raise ValueError("No known skills found in the job description.")

    sim, method = similarity(resume, job)
    parts = {"similarity": sim}
    if required:
        parts["mandatory"] = len(claimed & set(required)) / len(required)
    if preferred:
        parts["preferred"] = len(claimed & set(preferred)) / len(preferred)
    wanted = required + preferred
    if evidence is not None:
        parts["evidence"] = sum(strength(evidence.get(s, [])) for s in wanted) / len(wanted)

    # Missing components are left out and the other weights rescaled.
    total = sum(WEIGHTS[k] for k in parts)
    score = sum(WEIGHTS[k] * v for k, v in parts.items()) / total

    table = [
        {
            "skill": s,
            "type": "mandatory" if s in required else "preferred",
            "on_resume": s in claimed,
            "github_evidence": None if evidence is None else strength(evidence.get(s, [])),
        }
        for s in wanted
    ]
    return {
        "score": round(score * 100, 1),
        "components": {k: round(v * 100, 1) for k, v in parts.items()},
        "similarity_method": method,
        "skills": table,
        "missing_mandatory": [s for s in required if s not in claimed],
        "missing_preferred": [s for s in preferred if s not in claimed],
    }
