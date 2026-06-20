from typing import Any
from typing import Optional


class WeatherAppError(Exception):
    error = "WeatherAppError"
    message = "天気APIでエラーが発生しました"
    detail: Any = None
    status_code = 500

    def __init__(self, cause: Optional[BaseException] = None) -> None:
        super().__init__(self.message)
        self.cause = cause


class CityNotFoundError(WeatherAppError):
    error = "CityNotFoundError"
    detail = "都市名のスペルを確認してください。英語表記を推奨します。"
    status_code = 404

    def __init__(self, city: str, cause: Optional[BaseException] = None) -> None:
        self.city = city
        self.message = f"都市 '{city}' が見つかりません"
        super().__init__(cause)


class APIConnectionError(WeatherAppError):
    error = "APIConnectionError"
    message = "天気情報の取得に失敗しました"
    detail = "OpenWeatherMap APIとの接続に問題があります。"
    status_code = 503


class APIKeyError(WeatherAppError):
    error = "APIKeyError"
    message = "APIキーが設定されていません"
    detail = ".env に OPENWEATHERMAP_API_KEY を設定してください。"
    status_code = 500


class UnknownCityError(WeatherAppError):
    error = "UnknownCityError"
    message = "指定された都市はサポートされていません"
    detail = "利用可能な都市: tokyo, osaka, sapporo, nagoya, fukuoka, atsugi"
    status_code = 400
