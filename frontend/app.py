import os

import pandas as pd
import requests
import streamlit as st

API = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="ProofHire AI", layout="wide")
st.title("ProofHire AI")
st.caption("Evidence-based skill matching")

resume = st.file_uploader("Resume (PDF, max 5 MB)", type="pdf")
username = st.text_input("GitHub username (optional)")
consent = st.checkbox("I have permission to analyse this GitHub profile")
job = st.text_area("Job description", height=200)

if st.button("Analyse"):
    if not resume or not job.strip():
        st.error("Add a resume and a job description.")
        st.stop()
    if username and not consent:
        st.error("Tick the permission box to analyse GitHub.")
        st.stop()
    with st.spinner("Analysing..."):
        try:
            r = requests.post(
                f"{API}/match",
                files={"file": (resume.name, resume.getvalue(), "application/pdf")},
                data={"job_description": job, "github_username": username},
                timeout=180,
            )
        except requests.RequestException:
            st.error("Cannot reach the backend. Is uvicorn running?")
            st.stop()
    if not r.ok:
        st.error(r.json().get("detail") if "json" in r.headers.get("content-type", "") else r.text)
        st.stop()
    data = r.json()
    st.metric("Match score", f"{data['score']} / 100")
    st.write("Components:", data["components"])
    st.caption(f"Similarity: {data['similarity_method']}")
    st.dataframe(pd.DataFrame(data["skills"]), hide_index=True)
    st.subheader("Skill gaps")
    st.write("Mandatory:", ", ".join(data["missing_mandatory"]) or "None found")
    st.write("Preferred:", ", ".join(data["missing_preferred"]) or "None found")
    if data["github"]:
        st.subheader("Repository evidence")
        for skill, items in sorted(data["github"]["evidence"].items()):
            links = ", ".join(f"[{i['repo']}]({i['url']})" for i in items)
            st.markdown(f"**{skill}**: {links}")
    st.info("This shows evidence of skills, not proof of ability or authorship.")
