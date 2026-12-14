"""Find skill evidence in public repositories. Evidence is not proof of ability."""
import base64
import os
import re

import requests

from ai_engine.skills import extract_skills

API = "https://api.github.com"
MAX_REPOS = 10


def _get(path: str):
    headers = {"Accept": "application/vnd.github+json"}
    if token := os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    r = requests.get(API + path, headers=headers, timeout=15)
    if r.status_code == 404:
        return None
    if r.status_code in (403, 429):
        raise RuntimeError("GitHub refused the request, probably a rate limit. Set GITHUB_TOKEN.")
    r.raise_for_status()
    return r.json()


def _file_text(user: str, repo: str, path: str) -> str:
    item = _get(f"/repos/{user}/{repo}/{path}")
    if not item or "content" not in item:
        return ""
    return base64.b64decode(item["content"]).decode("utf-8", errors="ignore")


def score_repo(languages: list[str], readme: str, dependencies: str) -> dict[str, int]:
    """2 = found in code or dependencies, 1 = only mentioned in the README."""
    found = {s: 1 for s in extract_skills(readme)}
    for skill in extract_skills(" ".join(languages) + "\n" + dependencies):
        found[skill] = 2
    return found


def analyze_profile(username: str) -> dict:
    username = username.strip().rstrip("/").split("github.com/")[-1]
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", username):
        raise ValueError("Invalid GitHub username.")
    repos = _get(f"/users/{username}/repos?sort=pushed&per_page=30")
    if repos is None:
        raise ValueError("GitHub user not found.")
    evidence: dict[str, list[dict]] = {}
    checked = [r for r in repos if not r["fork"]][:MAX_REPOS]
    for repo in checked:
        name = repo["name"]
        languages = list(_get(f"/repos/{username}/{name}/languages") or {})
        readme = _file_text(username, name, "readme") + "\n" + (repo.get("description") or "")
        deps = _file_text(username, name, "contents/requirements.txt")
        for skill, level in score_repo(languages, readme, deps).items():
            evidence.setdefault(skill, []).append(
                {"repo": name, "url": repo["html_url"], "level": level}
            )
    return {"repos_checked": len(checked), "evidence": evidence}


def strength(items: list[dict]) -> float:
    """0 none, 0.4 README only, 0.7 one repo with code/deps, 1.0 two or more."""
    strong = sum(1 for i in items if i["level"] == 2)
    if strong >= 2:
        return 1.0
    if strong == 1:
        return 0.7
    return 0.4 if items else 0.0
