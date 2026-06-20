import httpx
import pytest

from app.services import openweather

MOCK_WEATHER_BY_CITY = {
    "Tokyo": {
        "temperature": 15.5,
        "description": "曇りがち",
        "humidity": 65,
    },
    "Osaka": {
        "temperature": 18.2,
        "description": "晴れ",
        "humidity": 58,
    },
    "Sapporo": {
        "temperature": 8.4,
        "description": "雪",
        "humidity": 72,
    },
    "Nagoya": {
        "temperature": 17.1,
        "description": "薄い雲",
        "humidity": 61,
    },
    "Fukuoka": {
        "temperature": 20.0,
        "description": "小雨",
        "humidity": 70,
    },
    "Atsugi,JP": {
        "temperature": 22.4,
        "description": "曇り",
        "humidity": 68,
    },
    "London": {
        "temperature": 12.5,
        "description": "薄い雲",
        "description_en": "few clouds",
        "humidity": 70,
    },
    "Paris": {
        "temperature": 14.3,
        "description": "晴天",
        "description_en": "clear sky",
        "humidity": 55,
    },
}


class MockResponse:
    def __init__(self, city: str, lang: str) -> None:
        self.city = city
        self.lang = lang

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        weather = MOCK_WEATHER_BY_CITY[self.city]
        description = (
            weather["description_en"]
            if self.lang == "en" and "description_en" in weather
            else weather["description"]
        )
        return {
            "name": self.city,
            "main": {
                "temp": weather["temperature"],
                "humidity": weather["humidity"],
            },
            "weather": [
                {
                    "description": description,
                }
            ],
        }


class MockForecastResponse:
    def __init__(self, city: str, lang: str, cnt: int) -> None:
        self.city = city
        self.lang = lang
        self.cnt = cnt

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        weather = MOCK_WEATHER_BY_CITY[self.city]
        description = (
            weather["description_en"]
            if self.lang == "en" and "description_en" in weather
            else weather["description"]
        )
        return {
            "city": {
                "name": self.city,
            },
            "list": [
                {
                    "dt_txt": f"2026-06-20 {index:02d}:00:00",
                    "main": {
                        "temp": weather["temperature"] + index,
                        "humidity": weather["humidity"],
                    },
                    "weather": [
                        {
                            "description": description,
                        }
                    ],
                }
                for index in range(self.cnt)
            ],
        }


class MockAsyncClient:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return None

    async def get(self, url, params):
        if params["q"] == "InvalidCity":
            request = httpx.Request("GET", url, params=params)
            response = httpx.Response(404, request=request)
            raise httpx.HTTPStatusError(
                "Not Found",
                request=request,
                response=response,
            )
        assert params["q"] in set(MOCK_WEATHER_BY_CITY)
        assert params["units"] == "metric"
        assert params["lang"] in {"ja", "en"}
        assert params["appid"] == "test_api_key"
        if url == openweather.OPENWEATHERMAP_CURRENT_URL:
            assert "cnt" not in params
            return MockResponse(params["q"], params["lang"])
        if url == openweather.OPENWEATHERMAP_FORECAST_URL:
            cnt = params.get("cnt", 3)
            assert 1 <= cnt <= 40
            return MockForecastResponse(params["q"], params["lang"], cnt)
        raise AssertionError(f"unexpected url: {url}")


class MockNotFoundAsyncClient:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return None

    async def get(self, url, params):
        request = httpx.Request("GET", url, params=params)
        response = httpx.Response(404, request=request)
        raise httpx.HTTPStatusError(
            "Not Found",
            request=request,
            response=response,
        )


class MockConnectionErrorAsyncClient:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return None

    async def get(self, url, params):
        request = httpx.Request("GET", url, params=params)
        raise httpx.ConnectError("connection failed", request=request)


class CacheTrackingAsyncClient:
    calls = 0
    fail = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return None

    async def get(self, url, params):
        CacheTrackingAsyncClient.calls += 1
        if CacheTrackingAsyncClient.fail:
            request = httpx.Request("GET", url, params=params)
            raise httpx.ConnectError("connection failed", request=request)
        if url == openweather.OPENWEATHERMAP_CURRENT_URL:
            return MockResponse(params["q"], params["lang"])
        if url == openweather.OPENWEATHERMAP_FORECAST_URL:
            cnt = params.get("cnt", 24)
            return MockForecastResponse(params["q"], params["lang"], cnt)
        raise AssertionError(f"unexpected url: {url}")


@pytest.fixture
def mock_openweathermap(monkeypatch):
    monkeypatch.setattr(openweather.httpx, "AsyncClient", MockAsyncClient)


@pytest.fixture
def mock_openweathermap_not_found(monkeypatch):
    monkeypatch.setattr(openweather.httpx, "AsyncClient", MockNotFoundAsyncClient)


@pytest.fixture
def mock_openweathermap_connection_error(monkeypatch):
    monkeypatch.setattr(
        openweather.httpx,
        "AsyncClient",
        MockConnectionErrorAsyncClient,
    )


@pytest.fixture
def mock_openweathermap_cache(monkeypatch):
    CacheTrackingAsyncClient.calls = 0
    CacheTrackingAsyncClient.fail = False
    monkeypatch.setattr(openweather.httpx, "AsyncClient", CacheTrackingAsyncClient)
    return CacheTrackingAsyncClient


@pytest.mark.parametrize(
    "city",
    ["tokyo", "osaka", "sapporo", "nagoya", "fukuoka", "atsugi"],
)
def test_get_supported_city_weather_returns_200(client, mock_openweathermap, city):
    response = client.get(f"/weather/{city}")

    assert response.status_code == 200


def test_get_tokyo_weather_returns_weather_fields(client, mock_openweathermap):
    response = client.get("/weather/tokyo")

    assert response.json() == {
        "city": "Tokyo",
        "temperature": 15.5,
        "weather_description": "曇りがち",
        "humidity": 65,
    }


def test_get_osaka_weather_returns_weather_fields(client, mock_openweathermap):
    response = client.get("/weather/osaka")

    assert response.json() == {
        "city": "Osaka",
        "temperature": 18.2,
        "weather_description": "晴れ",
        "humidity": 58,
    }


def test_get_sapporo_weather_returns_weather_fields(client, mock_openweathermap):
    response = client.get("/weather/sapporo")

    assert response.json() == {
        "city": "Sapporo",
        "temperature": 8.4,
        "weather_description": "雪",
        "humidity": 72,
    }


def test_get_nagoya_weather_returns_weather_fields(client, mock_openweathermap):
    response = client.get("/weather/nagoya")

    assert response.json() == {
        "city": "Nagoya",
        "temperature": 17.1,
        "weather_description": "薄い雲",
        "humidity": 61,
    }


def test_get_fukuoka_weather_returns_weather_fields(client, mock_openweathermap):
    response = client.get("/weather/fukuoka")

    assert response.json() == {
        "city": "Fukuoka",
        "temperature": 20.0,
        "weather_description": "小雨",
        "humidity": 70,
    }


def test_get_atsugi_weather_returns_weather_fields(client, mock_openweathermap):
    response = client.get("/weather/atsugi")

    assert response.status_code == 200
    assert response.json() == {
        "city": "厚木市",
        "temperature": 22.4,
        "weather_description": "曇り",
        "humidity": 68,
    }


def test_get_current_weather_with_city_returns_200(client, mock_openweathermap):
    response = client.get("/weather/current?city=London")

    assert response.status_code == 200


def test_get_current_weather_with_atsugi_returns_200(client, mock_openweathermap):
    response = client.get("/weather/current?city=Atsugi,JP")

    assert response.status_code == 200
    assert response.json()["city"] == "厚木市"


def test_get_current_weather_with_city_and_lang_returns_200(client, mock_openweathermap):
    response = client.get("/weather/current?city=Paris&lang=en")

    assert response.status_code == 200


def test_get_current_weather_with_lang_en_returns_english_description(
    client, mock_openweathermap
):
    response = client.get("/weather/current?city=Paris&lang=en")

    assert response.json() == {
        "city": "Paris",
        "temperature": 14.3,
        "weather_description": "clear sky",
        "humidity": 55,
    }


def test_get_current_weather_without_city_returns_422(client, mock_openweathermap):
    response = client.get("/weather/current")

    assert response.status_code == 422


def test_get_unsupported_city_returns_400(client, mock_openweathermap):
    response = client.get("/weather/sendai")

    assert response.status_code == 400


def test_get_unsupported_city_returns_error_message(client, mock_openweathermap):
    response = client.get("/weather/sendai")

    assert response.json() == {
        "error": "UnknownCityError",
        "message": "指定された都市はサポートされていません",
        "detail": "利用可能な都市: tokyo, osaka, sapporo, nagoya, fukuoka, atsugi",
    }


def test_get_unsupported_city_error_message_includes_atsugi(
    client, mock_openweathermap
):
    response = client.get("/weather/sendai")

    assert "atsugi" in response.json()["detail"]


def test_get_current_weather_unknown_city_returns_404(
    client, mock_openweathermap_not_found
):
    response = client.get("/weather/current?city=InvalidCity123")

    assert response.status_code == 404


def test_get_current_weather_unknown_city_returns_error_response(
    client, mock_openweathermap_not_found
):
    response = client.get("/weather/current?city=InvalidCity123")

    assert response.json() == {
        "error": "CityNotFoundError",
        "message": "都市 'InvalidCity123' が見つかりません",
        "detail": "都市名のスペルを確認してください。英語表記を推奨します。",
    }


def test_error_response_contains_error_message_detail(
    client, mock_openweathermap_not_found
):
    response = client.get("/weather/current?city=InvalidCity123")

    assert set(response.json()) == {"error", "message", "detail"}


def test_get_current_weather_connection_error_returns_503(
    client, mock_openweathermap_connection_error
):
    response = client.get("/weather/current?city=London")

    assert response.status_code == 503
    assert response.json() == {
        "error": "APIConnectionError",
        "message": "天気情報の取得に失敗しました",
        "detail": "OpenWeatherMap APIとの接続に問題があります。",
    }


def test_get_current_weather_without_api_key_returns_500(
    client, mock_openweathermap, monkeypatch
):
    monkeypatch.delenv("OPENWEATHERMAP_API_KEY", raising=False)

    response = client.get("/weather/current?city=London")

    assert response.status_code == 500
    assert response.json() == {
        "error": "APIKeyError",
        "message": "APIキーが設定されていません",
        "detail": ".env に OPENWEATHERMAP_API_KEY を設定してください。",
    }


def test_current_weather_uses_cache_within_ttl(client, mock_openweathermap_cache, monkeypatch):
    current_time = {"value": 1_000.0}
    monkeypatch.setattr(openweather.time, "time", lambda: current_time["value"])

    first_response = client.get("/weather/current?city=Atsugi,JP")
    second_response = client.get("/weather/current?city=Atsugi,JP")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert mock_openweathermap_cache.calls == 1


def test_current_weather_refreshes_after_cache_ttl_expires(
    client, mock_openweathermap_cache, monkeypatch
):
    current_time = {"value": 1_000.0}
    monkeypatch.setattr(openweather.time, "time", lambda: current_time["value"])

    first_response = client.get("/weather/current?city=Atsugi,JP")
    current_time["value"] = 2_000.0
    second_response = client.get("/weather/current?city=Atsugi,JP")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert mock_openweathermap_cache.calls == 2


def test_current_weather_returns_stale_cache_on_external_api_error(
    client, mock_openweathermap_cache, monkeypatch
):
    current_time = {"value": 1_000.0}
    monkeypatch.setattr(openweather.time, "time", lambda: current_time["value"])

    first_response = client.get("/weather/current?city=Atsugi,JP")
    cached_body = first_response.json()

    current_time["value"] = 2_000.0
    mock_openweathermap_cache.fail = True
    second_response = client.get("/weather/current?city=Atsugi,JP")

    assert second_response.status_code == 200
    assert second_response.json() == cached_body
    assert mock_openweathermap_cache.calls == 2


def test_forecast_uses_cache_within_ttl(client, mock_openweathermap_cache, monkeypatch):
    current_time = {"value": 1_000.0}
    monkeypatch.setattr(openweather.time, "time", lambda: current_time["value"])

    first_response = client.get("/weather/forecast?city=Atsugi,JP&cnt=24")
    second_response = client.get("/weather/forecast?city=Atsugi,JP&cnt=24")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert mock_openweathermap_cache.calls == 1


def test_get_forecast_returns_200(client, mock_openweathermap):
    response = client.get("/weather/forecast?city=Tokyo")

    assert response.status_code == 200


def test_get_forecast_with_atsugi_returns_200(client, mock_openweathermap):
    response = client.get("/weather/forecast?city=Atsugi,JP&cnt=8")

    assert response.status_code == 200
    assert response.json()["city"] == "厚木市"
    assert len(response.json()["forecasts"]) == 8


def test_get_forecast_response_contains_city_and_forecasts(client, mock_openweathermap):
    response = client.get("/weather/forecast?city=Tokyo")

    assert set(response.json()) == {"city", "forecasts"}


def test_get_forecast_items_contain_required_fields(client, mock_openweathermap):
    response = client.get("/weather/forecast?city=Tokyo")
    forecasts = response.json()["forecasts"]

    assert forecasts
    for forecast in forecasts:
        assert set(forecast) == {
            "datetime",
            "temperature",
            "weather_description",
            "humidity",
        }


def test_get_forecast_with_cnt_returns_requested_count(client, mock_openweathermap):
    response = client.get("/weather/forecast?city=Osaka&cnt=8")

    assert response.status_code == 200
    assert len(response.json()["forecasts"]) == 8


def test_get_forecast_with_cnt_zero_returns_422(client, mock_openweathermap):
    response = client.get("/weather/forecast?city=Tokyo&cnt=0")

    assert response.status_code == 422


def test_get_forecast_with_cnt_41_returns_422(client, mock_openweathermap):
    response = client.get("/weather/forecast?city=Tokyo&cnt=41")

    assert response.status_code == 422


def test_get_forecast_unknown_city_returns_404(client, mock_openweathermap_not_found):
    response = client.get("/weather/forecast?city=InvalidCity123")

    assert response.status_code == 404
    assert response.json() == {
        "error": "CityNotFoundError",
        "message": "都市 'InvalidCity123' が見つかりません",
        "detail": "都市名のスペルを確認してください。英語表記を推奨します。",
    }


def test_compare_weather_returns_200(client, mock_openweathermap):
    response = client.get("/weather/compare?cities=Tokyo,Osaka,Fukuoka")

    assert response.status_code == 200


def test_compare_weather_with_atsugi_returns_200(client, mock_openweathermap):
    response = client.get("/weather/compare?cities=atsugi,Tokyo,Osaka")

    assert response.status_code == 200


def test_compare_weather_with_atsugi_returns_expected_cities(
    client, mock_openweathermap
):
    response = client.get("/weather/compare?cities=atsugi,Tokyo,Osaka")

    assert [city["city"] for city in response.json()["cities"]] == [
        "厚木市",
        "Tokyo",
        "Osaka",
    ]


def test_compare_weather_returns_three_cities(client, mock_openweathermap):
    response = client.get("/weather/compare?cities=Tokyo,Osaka,Fukuoka")

    assert len(response.json()["cities"]) == 3


def test_compare_weather_returns_empty_errors_on_success(client, mock_openweathermap):
    response = client.get("/weather/compare?cities=Tokyo,Osaka,Fukuoka")

    assert response.json()["errors"] == []


def test_compare_weather_with_invalid_city_returns_200(client, mock_openweathermap):
    response = client.get("/weather/compare?cities=Tokyo,InvalidCity,Osaka")

    assert response.status_code == 200


def test_compare_weather_with_invalid_city_returns_successes_and_errors(
    client, mock_openweathermap
):
    response = client.get("/weather/compare?cities=Tokyo,InvalidCity,Osaka")
    body = response.json()

    assert [city["city"] for city in body["cities"]] == ["Tokyo", "Osaka"]
    assert body["errors"] == [
        {
            "city": "InvalidCity",
            "error": "都市が見つかりません",
        }
    ]


def test_compare_weather_without_cities_returns_422(client, mock_openweathermap):
    response = client.get("/weather/compare")

    assert response.status_code == 422


def test_compare_weather_with_empty_cities_returns_422(client, mock_openweathermap):
    response = client.get("/weather/compare?cities=")

    assert response.status_code == 422


def test_compare_weather_with_more_than_ten_cities_returns_422(
    client, mock_openweathermap
):
    cities = ",".join(["Tokyo"] * 11)
    response = client.get(f"/weather/compare?cities={cities}")

    assert response.status_code == 422


def test_compare_weather_strips_city_whitespace(client, mock_openweathermap):
    response = client.get("/weather/compare?cities=Tokyo,%20Osaka")

    assert response.status_code == 200
    assert [city["city"] for city in response.json()["cities"]] == ["Tokyo", "Osaka"]


def test_compare_weather_returns_duplicate_city_results(client, mock_openweathermap):
    response = client.get("/weather/compare?cities=Tokyo,Tokyo")

    assert response.status_code == 200
    assert [city["city"] for city in response.json()["cities"]] == ["Tokyo", "Tokyo"]
