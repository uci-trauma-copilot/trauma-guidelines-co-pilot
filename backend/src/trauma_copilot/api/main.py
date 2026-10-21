from fastapi import FastAPI

from trauma_copilot.api.routes.ask import router as ask_router
from trauma_copilot.api.routes.health import router as health_router


app = FastAPI(title="Trauma Guidelines Co-Pilot")
app.include_router(ask_router)
app.include_router(health_router)
