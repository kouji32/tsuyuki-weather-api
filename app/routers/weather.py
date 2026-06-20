import asyncio
from typing import Optional

from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query

from app.errors import CityNotFoundError
from app.errors import UnknownCityError
from app.schemas.weather import ComparisonError
from app.schemas.weather import ComparisonResponse
from app.schemas.weather import ForecastResponse
from app.schemas.weather import WeatherResponse
from app.services.openweather import SUPPORTED_CITIES
from app.services.openweather import fetch_current_weather
from app.services.openweather import fetch_forecast
from app.services.openweather import get_current_weather

router = APIRouter(prefix="/weather", tags=["weather"])


@router.get("/current", response_model=WeatherResponse)
async def read_current_weather(city: str, lang: str = "ja") -> WeatherResponse:
    return await fetch_current_weather(city, lang)


@router.get("/forecast", response_model=ForecastResponse)
async def read_forecast(
    city: str,
    lang: str = "ja",
    cnt: Optional[int] = Query(default=None, ge=1, le=40),
) -> ForecastResponse:
    return await fetch_forecast(city, lang, cnt)


@router.get("/compare", response_model=ComparisonResponse)
async def compare_weather(cities: str, lang: str = "ja") -> ComparisonResponse:
    city_names = [city.strip() for city in cities.split(",") if city.strip()]
    if not 1 <= len(city_names) <= 10:
        raise HTTPException(
            status_code=422,
            detail="cities は1〜10件で指定してください。",
        )

    results = await asyncio.gather(
        *(fetch_current_weather(city, lang) for city in city_names),
        return_exceptions=True,
    )

    weather_results: list[WeatherResponse] = []
    error_results: list[ComparisonError] = []
    for city, result in zip(city_names, results):
        if isinstance(result, WeatherResponse):
            weather_results.append(result)
        elif isinstance(result, CityNotFoundError):
            error_results.append(ComparisonError(city=city, error="都市が見つかりません"))
        else:
            error_results.append(
                ComparisonError(city=city, error="天気情報の取得に失敗しました")
            )

    return ComparisonResponse(cities=weather_results, errors=error_results)


@router.get("/{city}", response_model=WeatherResponse)
async def read_weather(city: str) -> WeatherResponse:
    city_key = city.lower()
    if city_key not in SUPPORTED_CITIES:
        raise UnknownCityError()

    return await get_current_weather(city_key)
