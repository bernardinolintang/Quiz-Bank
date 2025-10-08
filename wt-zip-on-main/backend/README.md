# Backend (Flask) — Findability, Assembly, Conversion, Difficulty, History, Guardrails, Solutions

## What this adds
- JWT auth (`/auth/login`, `/auth/whoami`) + `@require_role` guard.
- Findability: `GET /questions` with `q` (LIKE), `qs` (FTS ranked), `course`, `q_type`, `ext`, `difficulty`, `tags`, `used_after`, `used_before`, paging.
- Fast indexes: GIN FTS + common BTrees (created idempotently on start).
- Solutions: `POST /questions/<qid>/solutions`.
- Assembly:
  - `POST /assemblies/auto_build` (balanced diff mix; prefers not-recently-used).
  - `GET /assemblies/<id>/export?fmt=md|qti` (includes `times_used/last_used`, writes `usage_log` + bumps counters).
- Conversion: minimal **IMS QTI v2.1** XML export.
- Adaptive difficulty:
  - `POST /metrics/ingest`
  - `POST /metrics/recompute_difficulty` (weighted avg → easy/medium/hard; stores in `calibrated_difficulty` and updates `questions.difficulty`).
- History: `question_revisions` (scaffold) + `usage_log`.

## Run
```markdown
# Backend (Flask) — Findability, Assembly, Conversion, Difficulty, History, Guardrails, Solutions

## What this adds
- JWT auth (`/auth/login`, `/auth/whoami`) + `@require_role` guard.
- Findability: `GET /questions` with `q` (LIKE), `qs` (FTS ranked), `course`, `q_type`, `ext`, `difficulty`, `tags`, `used_after`, `used_before`, paging.
- Fast indexes: GIN FTS + common BTrees (created idempotently on start).
- Solutions: `POST /questions/<qid>/solutions`.
- Assembly:
  - `POST /assemblies/auto_build` (balanced diff mix; prefers not-recently-used).
  - `GET /assemblies/<id>/export?fmt=md|qti` (includes `times_used/last_used`, writes `usage_log` + bumps counters).
- Conversion: minimal **IMS QTI v2.1** XML export.
- Adaptive difficulty:
  - `POST /metrics/ingest`
  - `POST /metrics/recompute_difficulty` (weighted avg → easy/medium/hard; stores in `calibrated_difficulty` and updates `questions.difficulty`).
- History: `question_revisions` (scaffold) + `usage_log`.

## Run (local development)
```powershell
# Install python deps into a venv
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Run backend (dev)
python app.py
```

## Run full stack with Docker Compose
This repository contains a `docker-compose.yml` which brings up Postgres, the backend, and the frontend.

```powershell
docker compose up --build
```

Notes:
- When not using Docker the backend will fall back to a local SQLite file `dev.db` if `DATABASE_URL` is not reachable (convenience for local dev).
- Frontend Vite dev server defaults to `http://localhost:5173` and reads `VITE_API_URL` to determine the backend URL.
```
