# Trauma Guidelines Co-Pilot

Answers trauma care questions from the EAST practice management guidelines, with citations to the exact guideline page.

## Setup

Copy `.env.sample` to `.env` and fill in the keys. `APP_PASSCODE` is the passcode the login page asks for.

## Run the front end

Needs Node 20.19 or newer, and the backend running on port 8000.

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and sign in with the passcode.

Build with `npm run build`. Run tests with `npm test`.

## Run the back end

The easiest way to run the full app (backend + built frontend) is with Docker Compose from the repo root:

```
docker compose up --build
```

The app and API will run at http://localhost:8000 (health check at `/api/health`).

To run the backend locally without Docker (uses Python 3.13):

```
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
PYTHONPATH=backend/src uvicorn trauma_copilot.api.main:app --reload --port 8000
```

Run backend tests with:

```
PYTHONPATH=backend/src pytest backend/tests
```

Or inside Docker: `docker compose exec backend pytest`. Note that `test_guideline_citations.py` makes live LlamaCloud and Portkey/ZotGPT calls and skips if API keys are not set.

## Deploy (Render)

`backend/Dockerfile` builds both the React frontend and the FastAPI backend into a single container served on port `8000`.

1. On Render, create a new **Web Service** connected to the GitHub repository (`main` branch).
2. Set **Language / Runtime** to **Docker**.
3. Set **Docker Build Context Directory** to `.` (repo root) and **Dockerfile Path** to `backend/Dockerfile`.
4. Add the 4 keys from `.env.sample` under **Environment Variables**, plus `PORT`:
   - `PORTKEY_API_KEY`
   - `LLAMA_CLOUD_API_KEY`
   - `LLAMA_CLOUD_INDEX_ID`
   - `APP_PASSCODE`
   - `PORT=8000` (needed because `backend/Dockerfile` runs uvicorn on port `8000` while Render defaults to `10000`)
5. (Optional) Set **Health Check Path** to `/api/health`.
6. Click **Deploy Web Service**. Once live, open the `.onrender.com` URL and sign in with `APP_PASSCODE`.
