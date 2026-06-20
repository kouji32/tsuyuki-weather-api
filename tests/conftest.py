import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("OPENWEATHERMAP_API_KEY", "test_api_key")

from app.main import app
from app.services import openweather


@pytest.fixture(autouse=True)
def clear_weather_cache():
    openweather.clear_weather_cache()
    yield
    openweather.clear_weather_cache()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
