import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.errors import WeatherAppError
from app.config import get_allowed_origins
from app.routers.weather import router as weather_router
from app.schemas.error import ErrorResponse

logger = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def read_root() -> dict[str, str]:
    return {
        "service": "FastAPI天気情報API",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def read_health() -> dict[str, str]:
    return {
        "status": "healthy",
        "service": "FastAPI天気情報API",
    }


@app.exception_handler(WeatherAppError)
async def weather_app_error_handler(
    request: Request, exc: WeatherAppError
) -> JSONResponse:
    city = request.path_params.get("city") or request.query_params.get("city")
    cause = repr(exc.cause) if exc.cause else None
    logger.error(
        "weather_api_error city=%s endpoint=%s status_code=%s error=%s cause=%s",
        city,
        request.url.path,
        exc.status_code,
        exc.error,
        cause,
    )
    error_response = ErrorResponse(
        error=exc.error,
        message=exc.message,
        detail=exc.detail,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.model_dump(),
    )


@app.get("/app", response_class=FileResponse)
async def read_app() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.include_router(weather_router)
