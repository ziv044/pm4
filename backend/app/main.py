from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.api import game_router

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Backend API for PM4 - Israel Prime Minister Simulator",
    version="0.1.0",
)

# CORS for CLI access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(game_router, prefix="/game", tags=["game"])


@app.get("/")
async def root():
    return {"status": "online", "game": "PM4 - Israel Prime Minister Simulator"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
