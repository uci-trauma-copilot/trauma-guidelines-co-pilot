**Date:** October 13, 2026  

## 1. What I Changed

I established a Docker-based Python development environment and a minimal FastAPI application for the Trauma Guidelines Co-Pilot.

The changes include:

- Created a `backend/` directory with a Python package under `backend/src/trauma_copilot/`.
- Added a backend Dockerfile based on Python 3.12.
- Added `backend/requirements.txt` to manage Python dependencies.
- Created a minimal FastAPI application as the backend entry point.
- Created a `frontend/` directory with reserved folders for HTML, CSS, JavaScript, and images.
- Created temporary frontend files and a health-check route to test connectivity during initial setup.
- Added `compose.yml` to configure the backend container, local port, file mount, and environment variables.
- Created a local `.env` from `.env.sample`. This file is excluded from Git.

## 2. Current Repository Structure

```text
trauma-guidelines-co-pilot/
├── compose.yml
├── .dockerignore
├── .gitignore
├── .env.sample
├── .env
├── main.py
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
│   │               └── health.py   # Temporary route; currently commented
│   └── tests/
│       └── test_sample.py          # Empty test placeholder
├── frontend/
│   ├── index.html                  # Temporary page; currently commented
│   ├── html/
│   ├── css/
│   ├── js/
│   │   └── main.js                 # Temporary connection test; currently commented
│   └── assets/
│       └── images/
└── docs                           # Logs of What I have changed
```

Git does not track empty directories. `.gitkeep` files preserve reserved directories in the repository and have no application behavior. This is the placeholder to tell git do not remove empty folder.

| Folder | Responsibility |
|---|---|
| `backend/` | Python application, dependency manifest, and backend container definition. |
| `backend/src/` | Importable application source code. |
| `backend/src/trauma_copilot/` | Main Python package. |
| `api/` | FastAPI application and HTTP boundary. |
| `api/routes/` | Location for future API endpoints. |
| `backend/tests/` | Automated backend tests. The current placeholder does not contain tests. |
| `frontend/` | Reserved frontend source files. |
| `frontend/html/` | Reserved for additional HTML pages. |
| `frontend/css/` | Reserved for stylesheets. |
| `frontend/js/` | Browser JavaScript, including the inactive temporary connection test. |
| `frontend/assets/images/` | Images and related visual assets. |
| `east_trauma_pdfs/` | Existing guideline PDF corpus. |
| `docs/` | Team documentation and setup reports. |

## 3. What Docker Does

Docker packages an application and its runtime dependencies into an image. A container is a running instance of that image. This helps team members use a shared Python environment instead of relying on their individual local installations.

The backend Dockerfile:

- Uses Python 3.12 as the base runtime.
- Installs dependencies from `backend/requirements.txt`.
- Copies the backend source code into the image.
- Sets `PYTHONPATH` so Python can import the `trauma_copilot` package.
- Runs the application as a non-root user.
- Starts FastAPI through Uvicorn.

Docker Compose currently runs one backend container.

| Setting | Purpose |
|---|---|
| Port `8000` | Exposes the FastAPI application and API documentation on the developer's computer. |
| Bind mount | Makes local repository files visible inside the container. |
| `env_file: .env` | Loads backend configuration when the container is created. |
| `init: true` | Adds a small initialization process that helps handle shutdown signals and child processes. |

The published port is bound to `127.0.0.1` for local development.

The frontend does not currently have a separate container, and FastAPI does not currently serve the frontend files.

Automatic reload is disabled. Local Python changes are visible inside the container through the bind mount, but the application must be restarted to load them:

```powershell
docker compose restart backend
```

Docker does not run LlamaCloud or the model provider locally. Those remain external services.

The current Python dependencies and base image are not fully pinned, so builds performed at different times may install different versions.

`.gitignore` controls which files Git tracks. `.dockerignore` controls which files are sent to Docker during image builds. The local `.env` should be excluded from both Git and the Docker build context.

## 4. Application Code and Temporary Test Files

### Backend

`backend/src/trauma_copilot/api/main.py` currently creates the FastAPI application:

```python
from fastapi import FastAPI

app = FastAPI(title="Trauma Guidelines Co-Pilot")
```

No application routes are registered yet. FastAPI still provides its default API documentation at `/docs`.

The empty `__init__.py` files identify regular Python packages and support package organization and imports. They do not define API routes.

### Temporary Frontend and Backend Files

The repository contains temporary files created during the initial connection test:

| File | Purpose | Current Status |
|---|---|---|
| `backend/src/trauma_copilot/api/routes/health.py` | Defines the temporary `/api/health` endpoint. |
| `frontend/index.html` | Provides a temporary homepage and connection-test button. |
| `frontend/js/main.js` | Calls `/api/health` and displays the connection result. |
| `backend/tests/test_sample.py` | Reserves a location for a backend test. |

These files may be removed or replaced as the team implements application features.

## 5. Starting and Checking the Environment

Install and start Docker Desktop. Run the following commands from the repository root in PowerShell.

### Build and Start the Container

```powershell
docker compose up -d --build
docker compose ps
```

The backend should appear as running in the container list.

Open the API documentation:

- <http://localhost:8000/docs>

The current application does not register a homepage or health route. Requests to `/` and `/api/health` are therefore expected to return `404 Not Found`.

### Check Python and Dependencies

```powershell
docker compose exec backend python --version
docker compose exec backend python -m pip check
```

### Restart After Python Code Changes

```powershell
docker compose restart backend
```

### Stop the Container

```powershell
docker compose down
```

## 6. Adding Dependencies

### Python Dependencies

Python dependencies are managed in `backend/requirements.txt`.

Add each new package's installation name on a separate line. For example, if the application directly uses `httpx`, add:

```text
httpx
```

Rebuild the backend image and recreate the container:

```powershell
docker compose up -d --build backend
```

Check dependency compatibility and the new package:

```powershell
docker compose exec backend python -m pip check
```

Run the relevant tests and commit `requirements.txt` together with the code that uses the dependency.

### Configuration Changes

For a new environment variable:

1. Add a safe placeholder to `.env.sample`.
2. Document its purpose.
3. Update each developer's local `.env`.
4. Recreate the backend container to load the updated values.

```powershell
docker compose up -d --force-recreate backend
```

Restarting an existing container does not reload values from a changed `.env` file; the container must be recreated.
