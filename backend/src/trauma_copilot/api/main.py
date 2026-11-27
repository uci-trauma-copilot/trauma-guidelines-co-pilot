import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from trauma_copilot.api.auth import router as auth_router
from trauma_copilot.api.routes.ask import router as ask_router
from trauma_copilot.api.routes.guideline_pages import router as guideline_pages_router
from trauma_copilot.api.routes.health import router as health_router
from trauma_copilot.pipeline.answer import GUIDELINE_PDF_DIR, _get_portkey_client, _get_retriever


logger = logging.getLogger("trauma_copilot.api.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Build the retriever and Portkey client at startup so the first question isn't slow."""
    for name, get_client in (
        ("retriever", _get_retriever),
        ("Portkey client", _get_portkey_client),
    ):
        try:
            get_client()
        except Exception as exc:
            logger.warning("Could not warm %s: %s", name, type(exc).__name__)
    yield


app = FastAPI(title="Trauma Guidelines Co-Pilot", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(ask_router)
app.include_router(guideline_pages_router)
app.include_router(health_router)

# Serve the guideline PDFs so a source card can open one at its cited page.
if GUIDELINE_PDF_DIR.is_dir():
    app.mount("/api/guideline-pdfs", StaticFiles(directory=GUIDELINE_PDF_DIR), name="guideline-pdfs")

# Serve the built React app. Mounted last so /api/* routes take priority.
FRONTEND_DIST = Path(__file__).resolve().parents[4] / "frontend" / "dist"
if FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")