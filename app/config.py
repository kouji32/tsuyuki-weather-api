import os

from dotenv import load_dotenv

from app.errors import APIKeyError

load_dotenv()


def get_openweathermap_api_key() -> str:
    api_key = os.getenv("OPENWEATHERMAP_API_KEY")
    if not api_key:
        raise APIKeyError()
    return api_key


def get_allowed_origins() -> list[str]:
    origins = os.getenv(
        "ALLOWED_ORIGINS",
        ",".join(
            [
                "http://localhost:3000",
                "http://localhost:5173",
                "http://localhost:8092",
                "http://127.0.0.1:3000",
                "http://127.0.0.1:5173",
                "http://127.0.0.1:8092",
            ]
        ),
    )
    return [origin.strip() for origin in origins.split(",") if origin.strip()]
