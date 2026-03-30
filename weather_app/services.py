import httpx
from typing import Any, Tuple

from .config import get_settings
from .schemas import WeatherResponse

# Словарь для перевода условий погоды с английского на русский
WEATHER_CONDITIONS = {
    "CLEAR": "ясно",
    "PARTLY_CLOUDY": "малооблачно",
    "CLOUDY": "облачно с прояснениями",
    "OVERCAST": "пасмурно",
    "DRIZZLE": "морось",
    "LIGHT_RAIN": "небольшой дождь",
    "RAIN": "дождь",
    "MODERATE_RAIN": "умеренный дождь",
    "HEAVY_RAIN": "сильный дождь",
    "CONTINUOUS_HEAVY_RAIN": "длительный сильный дождь",
    "SHOWERS": "ливень",
    "WET_SNOW": "дождь со снегом",
    "LIGHT_SNOW": "небольшой снег",
    "SNOW": "снег",
    "SNOW_SHOWERS": "снегопад",
    "HAIL": "град",
    "THUNDERSTORM": "гроза",
    "THUNDERSTORM_WITH_RAIN": "гроза с дождем",
    "THUNDERSTORM_WITH_HAIL": "гроза с градом",
}

NOMINATIM_HEADERS = {
    "User-Agent": "weatther-app/0.1 (weather school project; contact via GitHub)",
}


async def get_coordinates(city: str) -> Tuple[float, float]:
    """
    Получает географические координаты (широту и долготу) для указанного города.

    Использует Nominatim API (OpenStreetMap) для геокодирования. Поддерживает русскоязычные запросы.

    Args:
        city (str): Название города на любом языке.

    Returns:
        Tuple[float, float]: Кортеж с координатами (широта, долгота).

    Raises:
        ValueError: Если город не найден или произошла ошибка при запросе к API.
    """
    normalized_city = city.strip().replace(" ", "+").lower()
    url = f"https://nominatim.openstreetmap.org/search?format=json&q={normalized_city}&accept-language=ru"

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(url, headers=NOMINATIM_HEADERS)
    except httpx.RequestError as exc:
        raise ValueError(
            "Не удалось связаться с сервисом геокодирования. Проверьте интернет-соединение."
        ) from exc

    if response.status_code != 200:
        raise ValueError(
            f"Город '{city}' не найден. Сервис геокодирования вернул ошибку."
        )

    try:
        data: list[Any] = response.json()
    except ValueError as exc:
        raise ValueError(
            f"Город '{city}' не найден. Некорректный ответ сервиса геокодирования."
        ) from exc

    if not data:
        raise ValueError(f"Город '{city}' не найден. Попробуйте изменить запрос.")

    try:
        lat = float(data[0]["lat"])
        lon = float(data[0]["lon"])
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ValueError(
            f"Город '{city}' не найден. Не удалось разобрать координаты."
        ) from exc

    return lat, lon


async def get_weather(city: str) -> WeatherResponse:
    """
    Получает текущие данные о погоде для указанного города через API Яндекс Погоды.

    Args:
        city (str): Название города.

    Returns:
        WeatherResponse: Объект с данными о погоде (город, температура, описание).

    Raises:
        ValueError: Если город не найден, не удалось получить координаты или ошибка API Яндекс Погоды.
    """
    try:
        lat, lon = await get_coordinates(city)
    except ValueError:
        raise

    query = f"""
    {{
      weatherByPoint(request: {{ lat: {lat}, lon: {lon} }}) {{
        now {{
          temperature
          condition
        }}
      }}
    }}
    """

    settings = get_settings()
    headers = {
        "X-Yandex-Weather-Key": settings.yandex_weather_api_key,
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                "https://api.weather.yandex.ru/graphql/query",
                headers=headers,
                json={"query": query},
            )
    except httpx.RequestError as exc:
        raise ValueError(
            "Не удалось обратиться к API Яндекс Погоды. Проверьте интернет-соединение."
        ) from exc

    if response.status_code != 200:
        raise ValueError(
            f"Ошибка API Яндекс Погоды (код {response.status_code}). Проверьте ключ YANDEX_WEATHER_API_KEY в .env."
        )

    try:
        payload: dict[str, Any] = response.json()
    except ValueError as exc:
        raise ValueError(
            "Ошибка API Яндекс Погоды: некорректный ответ (не JSON)."
        ) from exc

    errors = payload.get("errors")
    if errors:
        raise ValueError(f"Ошибка API Яндекс Погоды: {errors}")

    try:
        weather_point = payload["data"]["weatherByPoint"]
    except (KeyError, TypeError) as exc:
        raise ValueError(
            "Ошибка API Яндекс Погоды: неожиданная структура ответа (нет data.weatherByPoint)."
        ) from exc

    if weather_point is None:
        raise ValueError(
            "Погода для выбранного места недоступна в API (weatherByPoint = null)."
        )

    try:
        now = weather_point["now"]
        temperature = now["temperature"]
        condition = now["condition"]
    except (KeyError, TypeError) as exc:
        raise ValueError(
            "Ошибка API Яндекс Погоды: в ответе нет полей now.temperature / now.condition."
        ) from exc

    condition_ru = WEATHER_CONDITIONS.get(condition, condition)

    return WeatherResponse(
        city=city,
        temperature=float(temperature),
        description=str(condition_ru),
    )
