# Single-Container Docker Setup

**Date:** October 22, 2026
**Branch:** `feature/docker-container`

## 1. Summary

The app now runs as one Docker container: FastAPI serves both the API and the built React frontend at <http://localhost:8000>.

## 2. Problems Fixed

| Problem | Cause | Fix |
|---|---|---|
| Image crashed outside Compose with `ModuleNotFoundError: llama_cloud_retriever` | The retriever lived in the repo root, which the Dockerfile never copied. It only worked because Compose mounted the whole repo. | Moved the retriever into the package at `trauma_copilot/retrieval/`. |
| No frontend in the container | The Dockerfile only installed the backend. FastAPI served no pages. | Added a Node build stage and a static file mount in FastAPI. |
| Page failed to load at `localhost:8000` | Compose mounted the whole repo over `/workspace`, which hid the built frontend inside the image. | Compose now mounts only `backend/src` and `backend/scripts`. |
| Slow builds and risk of leaking keys | `.dockerignore` was empty, so `.env`, `.git`, `node_modules`, and the PDFs were sent to every build. | Filled in `.dockerignore`. |

## 3. What Changed

### Docker

- **`backend/Dockerfile`** now has two stages:
  1. `node:22-slim` installs frontend packages and runs `npm run build`.
  2. `python:3.13-slim` installs the backend and copies the built frontend to `/workspace/frontend/dist`.
- **`compose.yml`** mounts only `./backend/src` and `./backend/scripts`, so Python edits still show up without a rebuild, and the built frontend stays visible.
- **`.dockerignore`** excludes `.env`, `.git`, `.idea`, `.venv`, `__pycache__`, `node_modules`, `frontend/dist`, `east_trauma_pdfs`, and `docs`.

### Backend

- **`api/main.py`** serves `frontend/dist` at `/`. The mount comes after the API routers, so `/api/ask` and `/api/health` still work. If `frontend/dist` does not exist, the mount is skipped and the API runs alone.
- **`llama_cloud_retriever.py`** moved from the repo root to `backend/src/trauma_copilot/retrieval/llama_cloud_retriever.py`. The code is unchanged.
- **`pipeline/answer.py`** now imports the retriever from its new location:

## 4. Current Repository Structure

```text
trauma-guidelines-co-pilot/
├── compose.yml
├── .dockerignore
├── .env.sample
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── scripts/                     # Manual scripts, real API calls
│   │   ├── ask.py
│   │   └── try_retriever.py
│   ├── src/trauma_copilot/
│   │   ├── api/
│   │   │   ├── main.py              # FastAPI app + serves the frontend
│   │   │   ├── schemas.py
│   │   │   └── routes/
│   │   │       ├── ask.py           # POST /api/ask
│   │   │       └── health.py        # GET /api/health
│   │   ├── pipeline/
│   │   │   ├── answer.py            # Retrieve, generate, cite
│   │   │   └── verify.py            # Grounding check
│   │   └── retrieval/
│   │       └── llama_cloud_retriever.py
│   └── tests/                       # Automated pytest tests, no real API calls
│       ├── test_api.py
│       └── test_verify.py
├── frontend/                        # React + TypeScript + Vite
├── east_trauma_pdfs/
└── docs/
```

`backend/tests/` is only for pytest tests that fake external services. Pytest runs every `test_*.py` and `*_test.py` file in it, so scripts that call real APIs belong in `backend/scripts/`.

## 5. How to Run

### Full app

```powershell
docker compose up --build
```

Open <http://localhost:8000>.

Check the backend alone at <http://localhost:8000/api/health>. It should return `{"status":"ok","service":"backend"}`.

Frontend changes need `docker compose up --build` to appear in the container.
