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

## Instructions to Run

1. Open Docker Desktop
2. Open Windows Powershell (on Windows)
3. Navigate to the project folder:
```bash
cd path\to\folder\dsa3101-2510-quiz-bank-4
```
4. Build and run the container:
```bash
docker compose up --build
```
5. Open localhost:8501 on browser