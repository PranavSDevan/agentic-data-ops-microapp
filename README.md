# Agentic Data Quality & Pipeline Operations MicroApp

A lightweight Python microapp for monitoring pipeline runs, inspecting failed records, explaining data-quality failures, recommending remediation, and logging approval requests.

## Features
- Pipeline execution dashboard and health metrics
- Failed-record inspection and failure explanation
- Agent tools: pipeline status, health summary, failed-record inspection, failure explanation, remediation proposal
- Optional Groq LLM tool calling; local deterministic tool routing works without a key
- Structured remediation proposals and human approval queue
- No source data is modified by this demo

## Stack
Python, FastAPI, SQLite, REST APIs, optional Groq LLM.

## Run on Windows PowerShell
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000 (dashboard) and http://127.0.0.1:8000/docs (API docs).

To enable LLM tool calling, add a Groq API key to `.env` and restart the server. Without it, the local tool-routing mode remains available.

## Demo scenario
The database is seeded on first launch with three synthetic pipeline runs, including a failed Daily Orders ELT run containing malformed currency and a missing required field.

## Safety
The application is read-only with respect to pipeline/source data. It proposes remediation but does not execute it. Approval requests are logged as `PENDING`; no automatic data mutation occurs.

## REST API
- `GET /api/health`
- `GET /api/runs`
- `GET /api/summary`
- `GET /api/runs/{run_id}/failed-records`
- `GET /api/runs/{run_id}/explain`
- `POST /api/runs/{run_id}/propose-remediation`
- `POST /api/chat` with `{"question":"..."}`
- `POST /api/approvals` with `{"action":"...","details":"..."}`
