import requests
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from ai_engine.github_analyzer import analyze_profile
from ai_engine.matcher import match
from ai_engine.resume_parser import MAX_BYTES, pdf_to_text
from ai_engine.skills import extract_skills

app = FastAPI(title="ProofHire AI", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "healthy"}


def _read_resume(file: UploadFile) -> str:
    try:
        return pdf_to_text(file.file.read(MAX_BYTES + 1))
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.post("/resume")
def resume(file: UploadFile = File(...)):
    return {"skills": extract_skills(_read_resume(file))}


@app.post("/match")
def match_job(
    file: UploadFile = File(...),
    job_description: str = Form(..., max_length=20000),
    github_username: str = Form(""),
):
    text = _read_resume(file)
    try:
        github = analyze_profile(github_username.strip()) if github_username.strip() else None
        result = match(text, job_description, github["evidence"] if github else None)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except (RuntimeError, requests.RequestException) as exc:
        raise HTTPException(502, str(exc)) from exc
    result["github"] = github
    return result
