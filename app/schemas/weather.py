from pydantic import BaseModel


class WeatherResponse(BaseModel):
    city: str
    temperature: float
    weather_description: str
    humidity: int


class ForecastItem(BaseModel):
    datetime: str
    temperature: float
    weather_description: str
    humidity: int


class ForecastResponse(BaseModel):
    city: str
    forecasts: list[ForecastItem]


class ComparisonError(BaseModel):
    city: str
    error: str


class ComparisonResponse(BaseModel):
    cities: list[WeatherResponse]
    errors: list[ComparisonError] = []
