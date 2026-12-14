# ProofHire AI

Matches a resume against a job description and checks public GitHub repositories for supporting evidence.

## Run (Windows PowerShell)
    python -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    pytest
    uvicorn backend.main:app --reload

In a second terminal (activate venv again):

    streamlit run frontend/app.py

Optional environment variables, set in the backend terminal:
- `$env:GITHUB_TOKEN="..."` raises the GitHub rate limit (recommended).
- `$env:USE_EMBEDDINGS="1"` uses MiniLM (needs `pip install sentence-transformers`).

## Scoring
S = 0.40 similarity + 0.30 mandatory coverage + 0.20 GitHub evidence + 0.10 preferred coverage.
Components that are not available are left out and the other weights rescaled.
The weights are starting guesses and have not been validated.

## Limitations
- Skills come from a fixed list in `ai_engine/skills.py`.
- Negations such as "no experience in Java" still count as a mention.
- GitHub: 10 recently pushed non-fork repositories; reads languages, README and root requirements.txt, not source code.
- Scanned PDFs are not supported.
- No accounts or database. Do not host it publicly without access controls and rate limits.
