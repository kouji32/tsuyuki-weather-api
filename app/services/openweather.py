import logging
import time
from typing import Optional

import httpx

from app.config import get_openweathermap_api_key
from app.errors import APIConnectionError
from app.errors import CityNotFoundError
from app.schemas.weather import ForecastItem
from app.schemas.weather import ForecastResponse
from app.schemas.weather import WeatherResponse

OPENWEATHERMAP_CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
OPENWEATHERMAP_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
CURRENT_CACHE_TTL_SECONDS = 600
FORECAST_CACHE_TTL_SECONDS = 1800
SUPPORTED_CITIES = {
    "tokyo": "Tokyo",
    "osaka": "Osaka",
    "sapporo": "Sapporo",
    "nagoya": "Nagoya",
    "fukuoka": "Fukuoka",
    "atsugi": "Atsugi,JP",
}
logger = logging.getLogger(__name__)
_WEATHER_CACHE: dict[str, dict[str, object]] = {}
ATSUGI_QUERY = "Atsugi,JP"
ATSUGI_DISPLAY_NAME = "厚木市"
CITY_ALIASES = {
    "atsugi": ATSUGI_QUERY,
    "厚木": ATSUGI_QUERY,
    "厚木市": ATSUGI_QUERY,
}


def normalize_city_query(city: str) -> str:
    city_name = city.strip()
    return CITY_ALIASES.get(city_name.lower(), CITY_ALIASES.get(city_name, city_name))


def display_city_name(api_city: str, requested_city: str) -> str:
    if normalize_city_query(requested_city) == ATSUGI_QUERY:
        return ATSUGI_DISPLAY_NAME
    return api_city


def _cache_key(prefix: str, city: str, lang: str, cnt: Optional[int] = None) -> str:
    normalized_city = normalize_city_query(city)
    if cnt is None:
        return f"{prefix}:{normalized_city}:{lang}"
    return f"{prefix}:{normalized_city}:{lang}:{cnt}"


def _get_cache_entry(key: str) -> Optional[dict[str, object]]:
    return _WEATHER_CACHE.get(key)


def _is_cache_fresh(entry: dict[str, object], ttl_seconds: int) -> bool:
    timestamp = float(entry["timestamp"])
    return (time.time() - timestamp) < ttl_seconds


def _set_cache(key: str, data: object) -> None:
    _WEATHER_CACHE[key] = {
        "timestamp": time.time(),
        "data": data,
    }


def _get_stale_cache_data(key: str) -> Optional[object]:
    entry = _get_cache_entry(key)
    if entry is None:
        return None
    return entry["data"]


def clear_weather_cache() -> None:
    _WEATHER_CACHE.clear()


async def fetch_current_weather(city: str, lang: str = "ja") -> WeatherResponse:
    api_city = normalize_city_query(city)
    cache_key = _cache_key("current", api_city, lang)
    cache_entry = _get_cache_entry(cache_key)
    if cache_entry is not None and _is_cache_fresh(cache_entry, CURRENT_CACHE_TTL_SECONDS):
        logger.info("Using weather cache: %s", cache_key)
        return cache_entry["data"]  # type: ignore[return-value]

    logger.info("Refreshing weather cache: %s", cache_key)
    params = {
        "q": api_city,
        "units": "metric",
        "lang": lang,
        "appid": get_openweathermap_api_key(),
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(OPENWEATHERMAP_CURRENT_URL, params=params)
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                raise CityNotFoundError(city, exc) from exc
            stale_cache = _get_stale_cache_data(cache_key)
            if stale_cache is not None:
                logger.info("OpenWeatherMap failed. Returning stale cache.")
                return stale_cache  # type: ignore[return-value]
            raise APIConnectionError(exc) from exc
        except httpx.RequestError as exc:
            stale_cache = _get_stale_cache_data(cache_key)
            if stale_cache is not None:
                logger.info("OpenWeatherMap failed. Returning stale cache.")
                return stale_cache  # type: ignore[return-value]
            raise APIConnectionError(exc) from exc

    weather = WeatherResponse(
        city=display_city_name(data["name"], city),
        temperature=data["main"]["temp"],
        weather_description=data["weather"][0]["description"],
        humidity=data["main"]["humidity"],
    )
    _set_cache(cache_key, weather)
    return weather


async def fetch_forecast(
    city: str, lang: str = "ja", cnt: Optional[int] = None
) -> ForecastResponse:
    api_city = normalize_city_query(city)
    cache_key = _cache_key("forecast", api_city, lang, cnt)
    cache_entry = _get_cache_entry(cache_key)
    if cache_entry is not None and _is_cache_fresh(cache_entry, FORECAST_CACHE_TTL_SECONDS):
        logger.info("Using weather cache: %s", cache_key)
        return cache_entry["data"]  # type: ignore[return-value]

    logger.info("Refreshing weather cache: %s", cache_key)
    params = {
        "q": api_city,
        "units": "metric",
        "lang": lang,
        "appid": get_openweathermap_api_key(),
    }
    if cnt is not None:
        params["cnt"] = cnt

    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(OPENWEATHERMAP_FORECAST_URL, params=params)
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                raise CityNotFoundError(city, exc) from exc
            stale_cache = _get_stale_cache_data(cache_key)
            if stale_cache is not None:
                logger.info("OpenWeatherMap failed. Returning stale cache.")
                return stale_cache  # type: ignore[return-value]
            raise APIConnectionError(exc) from exc
        except httpx.RequestError as exc:
            stale_cache = _get_stale_cache_data(cache_key)
            if stale_cache is not None:
                logger.info("OpenWeatherMap failed. Returning stale cache.")
                return stale_cache  # type: ignore[return-value]
            raise APIConnectionError(exc) from exc

    forecast = ForecastResponse(
        city=display_city_name(data["city"]["name"], city),
        forecasts=[
            ForecastItem(
                datetime=item["dt_txt"],
                temperature=item["main"]["temp"],
                weather_description=item["weather"][0]["description"],
                humidity=item["main"]["humidity"],
            )
            for item in data["list"]
        ],
    )
    _set_cache(cache_key, forecast)
    return forecast


async def get_current_weather(city: str) -> WeatherResponse:
    return await fetch_current_weather(SUPPORTED_CITIES[city])


async def get_tokyo_current_weather() -> WeatherResponse:
    return await get_current_weather("tokyo")
