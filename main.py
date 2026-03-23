"""Orion Backend — FastAPI main application"""
import sys
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from loguru import logger

from core.config import get_settings
from api.routes.agent import router as agent_router
from api.routes.memory import router as memory_router
from api.routes.auth import router as auth_router
from api.routes.whatsapp import router as whatsapp_router
from api.routes.voice import router as voice_router

settings = get_settings()

# ── Logging setup ─────────────────────────────────────────────────────────────
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan> - <level>{message}</level>",
    level="INFO" if settings.environment == "production" else "DEBUG",
    colorize=settings.environment != "production",
)
if settings.environment == "production":
    logger.add("logs/orion.log", rotation="100 MB", retention="30 days", level="INFO")


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Orion starting | env={settings.environment}")
    yield
    logger.info("Orion shutting down")
    try:
        from tools.browser.session import browser_manager
        await browser_manager.shutdown()
    except Exception:
        pass


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Orion AI Agent API",
    description="Personal + Travel execution agent",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.environment != "production" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Global error handler ──────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_error_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error on {request.url}: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc) if settings.environment != "production" else ""},
    )


# ── Routes ───────────────────────────────────────────────────────────────────
app.include_router(agent_router,    prefix="/api/agent",       tags=["agent"])
app.include_router(memory_router,   prefix="/api/memory",      tags=["memory"])
app.include_router(auth_router,     prefix="/api/auth/google", tags=["auth"])
app.include_router(whatsapp_router, prefix="/api/whatsapp",    tags=["whatsapp"])
app.include_router(voice_router,    prefix="/api/voice",       tags=["voice"])


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "orion-backend",
        "environment": settings.environment,
        "version": "0.1.0",
    }


@app.get("/")
async def root():
    return {"message": "Orion API", "docs": "/docs"}
