from fastapi.testclient import TestClient

from ai_engine import github_analyzer as gh
from ai_engine.matcher import match, split_job_skills
from ai_engine.skills import extract_skills
from backend.main import app

client = TestClient(app)
JOB = "Requirements:\nPython, SQL, PyTorch\nNice to have:\nDocker"


def make_pdf(text: str) -> bytes:
    """Build a one-page PDF so the tests need no PDF-writing library."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
    ]
    pdf, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    xref = len(pdf)
    pdf += b"xref\n0 6\n0000000000 65535 f \n"
    pdf += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return pdf + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % xref


def test_no_false_substring_matches():
    assert extract_skills("JavaScript and GitHub") == ["JavaScript"]


def test_job_sections():
    assert split_job_skills(JOB) == (["PyTorch", "Python", "SQL"], ["Docker"])


def test_match_gaps_and_evidence():
    evidence = {"Python": [{"repo": "a", "url": "u", "level": 2}]}
    result = match("Python and SQL developer", JOB, evidence)
    assert result["missing_mandatory"] == ["PyTorch"]
    assert result["missing_preferred"] == ["Docker"]
    assert result["components"]["evidence"] == 17.5
    assert 0 <= result["score"] <= 100


def test_no_github_means_no_evidence_component():
    assert "evidence" not in match("Python", JOB)["components"]


def test_repo_scoring():
    assert gh.score_repo(["Python"], "uses Docker", "torch==2.0") == {
        "Docker": 1, "Python": 2, "PyTorch": 2}


def test_analyze_profile_with_fake_api(monkeypatch):
    def fake(path):
        if path.startswith("/users/"):
            return [{"name": "demo", "fork": False, "html_url": "u", "description": None}]
        if path.endswith("/languages"):
            return {"Python": 100}
        return None

    monkeypatch.setattr(gh, "_get", fake)
    assert gh.analyze_profile("someone")["evidence"]["Python"][0]["level"] == 2


def test_api_match():
    r = client.post("/match", files={"file": ("r.pdf", make_pdf("Python SQL"))},
                    data={"job_description": JOB})
    assert r.status_code == 200, r.text
    assert r.json()["missing_mandatory"] == ["PyTorch"]


def test_api_rejects_non_pdf():
    assert client.post("/resume", files={"file": ("r.pdf", b"hello")}).status_code == 400
