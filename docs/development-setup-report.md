# Capstone Development Setup Report

**Project:** Trauma Guidelines Co-Pilot  
**Date:** October 13, 2026  
**Scope:** Current repository structure, Docker development environment, and temporary frontend/backend integration.

## 1. What We Changed

We established a minimal development environment that runs a static frontend and a Python API together. The purpose is to let team members verify the basic application connection before integrating retrieval, generation, and RAG orchestration.

The changes include:

- Created a `backend/` directory with a Python package under `backend/src/trauma_copilot/`.
- Added a backend Dockerfile based on Python 3.12, with dependencies installed from `backend/requirements.txt`.
- Simplified dependency management to a single `requirements.txt`; the earlier `requirements.in` file was removed.
- Added a FastAPI application and a separate health-check router.
- Replaced the backend's temporary `sleep infinity` command with a running Uvicorn API server. Automatic reload has been removed; restart the backend after changing Python code.
- Created a `frontend/` directory; the current minimal frontend contains only `index.html` and `js/main.js`.
- Added a temporary homepage and JavaScript connection test.
- Configured FastAPI to serve the homepage and JavaScript directly, alongside the API.
- Added `compose.yml` to manage a single backend service, its local port, file mount, and environment variables. Docker health checks and frontend startup dependencies have been removed.
- Created a local `.env` from `.env.sample`. Its values must be configured by each developer, and the file is excluded from Git.

The current application uses one FastAPI container. The frontend Dockerfile, Nginx configuration, and separate frontend service have been removed.

Existing root-level retrieval scripts and the PDF directory remain in their original locations. They have not yet been connected to the API.

## 2. Current Repository Structure

```text
trauma-guidelines-co-pilot/
├── compose.yml
├── .dockerignore
├── .gitignore
├── .env.sample
├── .env                         # Local only; do not commit
├── main.py                      # Original sample Python entry point
├── llama_cloud_retriever.py
├── llamaparse_retriever_test.py
├── east_trauma_pdfs/
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── src/
│   │   └── trauma_copilot/
│   │       ├── __init__.py
│   │       └── api/
│   │           ├── __init__.py
│   │           ├── main.py
│   │           └── routes/
│   │               ├── __init__.py
│   │               └── health.py
│   └── tests/
│       └── test_sample.py        # Currently empty
├── frontend/
│   ├── index.html
│   └── js/
│       └── main.js
└── docs/
    └── development-setup-report.md
```

Only the minimal frontend files are currently required. Additional frontend folders can be added when needed.

| Folder | Responsibility |
|---|---|
| `backend/` | Python application, dependency manifest, and backend container definition. |
| `backend/src/` | Importable application source code. |
| `backend/src/trauma_copilot/` | Main Python package. |
| `api/` | FastAPI application and HTTP boundary. |
| `api/routes/` | HTTP endpoint definitions, currently only the health check. |
| `backend/tests/` | Automated backend tests. The current placeholder does not contain tests. |
| `frontend/` | Static web files served directly by FastAPI. |
| `frontend/js/` | Browser JavaScript. |
| `east_trauma_pdfs/` | Existing guideline PDF corpus. |
| `docs/` | Team documentation and setup reports. |

## 3. What Docker Does

Docker packages an application and its runtime dependencies into an image. A container is a running instance of that image. This reduces differences between developers' local Python installations and lets the team start services using shared configuration.

The backend image installs Python packages, copies backend source code, and runs the application as a non-root user. `PYTHONPATH=/workspace/backend/src` lets Python import the `trauma_copilot` package.

FastAPI serves both the static frontend and API from one container. The Dockerfile copies backend source and the frontend HTML/JS into the image. During development, Compose mounts the local repository at `/workspace`, making file changes visible inside the container.

| Setting | Purpose |
|---|---|
| Port `8000` | Exposes the homepage, JavaScript, API, and API documentation. |
| Bind mount | Makes local repository files visible inside the container. |
| `env_file: .env` | Loads backend configuration at container creation time. |

The published port is bound to `127.0.0.1` for local development. There is no separate frontend container, Nginx proxy, Docker health check, or automatic reload. After changing Python code, run `docker compose restart backend`. HTML/JS edits normally require only a browser refresh.

Docker does not host LlamaCloud or the model provider locally. Those remain external services. It also does not guarantee identical future builds while dependency versions and image tags remain unpinned.

`.gitignore` controls which files Git tracks. `.dockerignore` controls which files are sent in the Docker build context. These are separate mechanisms; neither replaces the other. The current `.dockerignore` should be reviewed before expanding image COPY instructions, particularly to exclude `.env` and unnecessary files.

## 4. What the Temporary Code Does

### Backend

`backend/src/trauma_copilot/api/main.py` creates the FastAPI application, includes the health router with the `/api` prefix, serves `frontend/index.html` at `/`, and mounts `frontend/js/` at `/js`.

`api/routes/health.py` defines `GET /api/health`, which returns:

```json
{"status": "ok", "service": "backend"}
```

This endpoint checks that the API process is responding. It does not test LlamaCloud credentials, retrieval quality, model access, or generation.

The empty `__init__.py` files identify regular Python packages. They support package organization and imports; they do not define HTTP routes.

### Frontend

`frontend/index.html` provides a temporary homepage and a “Test backend connection” button.

`js/main.js` sends a request to `/api/health` when the button is clicked. It uses a five-second timeout, checks the returned status and service name, and displays success or failure. It disables the button while a request is running.

FastAPI returns the homepage at `/` and JavaScript at `/js/main.js`. Browser JavaScript requests the relative URL `/api/health` on the same server, so no proxy or CORS configuration is needed for this page.

```text
Browser at localhost:8000
    → FastAPI serves the HTML and JavaScript
    → Button sends /api/health to FastAPI
    → Health router returns JSON
    → Browser displays the result
```
This is a connectivity scaffold. It does not yet provide question answering, retrospective review, or clinical citation validation. If the team proceeds with React and TypeScript, the current static frontend structure and development service will need to be adapted.

### Existing Retrieval Code

`llama_cloud_retriever.py` connects to LlamaCloud, retrieves relevant chunks, and extracts content and source metadata. `llamaparse_retriever_test.py` manually exercises that integration and prints results. It calls a real external service and should not be treated as a credential-free unit test.

The root-level `main.py` is the original sample script and is not the FastAPI startup entry point.

## 5. Starting and Checking the Environment

Install and start Docker Desktop, then run these commands from the repository root in PowerShell.

For first-time setup, copy the environment template only if `.env` does not already exist:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.sample .env }
```

Fill in the appropriate values locally. Do not commit `.env` or put backend API keys into frontend JavaScript.

```powershell
docker compose up -d --build --remove-orphans
docker compose ps
```

Open:

- Frontend: <http://localhost:8000>
- API documentation: <http://localhost:8000/docs>
- Backend health check: <http://localhost:8000/api/health>

Click the frontend connection-test button to exercise the API request from the page. Additional checks are:

```powershell
docker compose exec backend python --version
docker compose exec backend python -m pip check
docker compose exec backend python -c "import llama_cloud, dotenv, pytest, fastapi, uvicorn; print('Dependencies OK')"
docker compose logs backend

```

For a manual cloud retrieval check, after configuring valid credentials and an index:

```powershell
docker compose exec backend python llamaparse_retriever_test.py
```

That command may consume service quota. To stop the development services:

```powershell
docker compose down
```

## 6. Adding Dependencies

### Python Dependencies

The team currently maintains only `backend/requirements.txt`. Add the package's installation name on a new line. For example, if the application begins directly using `httpx`, add:

```text
httpx
```

Even if another package already installs it indirectly, listing it explicitly records that the application depends on it. When an approved version is known, use `package-name==version` with the actual tested version to reduce unexpected updates.

Rebuild and recreate the backend, then check the environment:

```powershell
docker compose up -d --build backend
docker compose exec backend python -m pip check
docker compose exec backend python -c "import httpx; print(httpx.__version__)"
```

Run the relevant tests, and commit `requirements.txt` with the code that uses the new package. Installation names and Python import names can differ; for example, `python-dotenv` is imported as `dotenv`.

Installing a package manually inside a running container is insufficient for team setup: it is not recorded in the image definition and is lost when the container is replaced. Add it to the manifest and rebuild instead. The current Dockerfile does not use `--require-hashes`, so manually maintained entries do not need hashes.

### Frontend Dependencies

The current static frontend has no `package.json`, Node runtime, or npm installation step. Do not add JavaScript libraries to the Python requirements file.

If the team initializes React/TypeScript or another npm-based frontend, manage its packages in `frontend/package.json` and the associated lockfile, commit both, and configure a Node-based development service. In that future setup, `npm install package-name` adds a dependency and `npm ci` installs the committed dependency set.

### Configuration Changes

For a new environment variable, add a safe placeholder to `.env.sample`, document its purpose, and let each developer update their local `.env`. Recreate the backend to load changed environment values:

```powershell
docker compose up -d --force-recreate backend
```

## 7. Remaining Architecture Work

The proposed RAG module directories have not yet been created:

- `automation/`: Retrieval-to-generation orchestration and failure handling.
- `retrieval/`: Search adapters and source metadata handling.
- `generation/`: Model calls and structured answer generation.
- `contracts/`: Shared request, chunk, answer, and citation structures.
- `backend/scripts/`: Manual integration checks and offline ingestion commands.

These can initially live in one backend service. The team should agree on interfaces before moving existing teammate-owned code. Document ingestion should remain separate from the interactive request path.

The intended API should call orchestration, which then calls retrieval and generation and returns an answer with citations. No-evidence behavior, timeouts, error handling, and citation checks still need implementation and tests. `test_sample.py` is currently empty.

The current root does not contain `AGENTS.md`. If the team adopts the previously discussed agent instructions, place an updated copy in the repository and reconcile its proposed architecture with the actual implementation.

## 8. Verification Status

The earlier two-container setup passed connectivity checks. The current setup has been simplified to one FastAPI service. Verify the homepage, `/js/main.js`, `/api/health`, and `/docs` after rebuilding. These checks do not verify the complete RAG workflow, cloud credentials, or clinical accuracy.

