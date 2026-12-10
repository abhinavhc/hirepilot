"""HirePilot API entry point.

Run with:  uvicorn main:app --reload --port 8000
Interactive API docs (OpenAPI) are served at /docs automatically.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.database import ensure_indexes
from config.settings import settings
from routes.routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ensure_indexes()
    yield


app = FastAPI(title="HirePilot API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "hirepilot-api"}


app.include_router(router)
