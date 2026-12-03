import asyncio
import logging
import sys
from contextlib import asynccontextmanager

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.logging import configure_logging

settings = get_settings()
configure_logging(settings.opspilot_log_level)
logger = logging.getLogger("opspilot.backend")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Starting OpsPilot FastAPI backend (env=%s)", settings.opspilot_env)
    yield
    logger.info("Shutting down OpsPilot FastAPI backend")


app = FastAPI(
    title="OpsPilot Control Plane API",
    version="0.2.0",
    description="Local-first Multi-Agent AI SRE & DevOps Control Plane",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:3000",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "path": request.url.path},
    )


app.include_router(api_v1_router)


@app.get("/", tags=["root"])
def root() -> dict[str, str]:
    return {"service": "opspilot-backend", "api_v1": "/api/v1/health"}
