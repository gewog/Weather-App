import asyncio
import os
import sys

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import ValidationError

from weather_app.schemas import WeatherResponse
from weather_app.services import get_weather

app = FastAPI(debug=True)


@app.get("/weather/{city}", response_model=WeatherResponse)
async def weather(city: str) -> WeatherResponse:
    """Эндпоинт FastAPI для получения погоды по названию города.

    Args:
        city (str): Название города.

    Returns:
        WeatherResponse: Объект с данными о погоде (город, температура, описание).

    Raises:
        HTTPException: Если город не найден, ошибка API или не настроен ключ.
    """
    try:
        return await get_weather(city)
    except ValidationError:
        raise HTTPException(
            status_code=503,
            detail="Не задан или неверный ключ API. Скопируйте .env.example в .env и укажите YANDEX_WEATHER_API_KEY.",
        ) from None
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


async def cli_weather(city: str) -> bool:
    """Запрашивает погоду для города и печатает результат или сообщение об ошибке.

    Args:
        city (str): Название города из аргументов CLI.

    Returns:
        bool: True при успехе, False при ошибке (повторный ввод по желанию пользователя).
    """
    try:
        weather_data = await get_weather(city)
        print(
            f"Погода в {weather_data.city}: {weather_data.temperature}°C, {weather_data.description}"
        )
        return True
    except ValidationError:
        print(
            "Ошибка: не задан ключ API. Скопируйте .env.example в .env и укажите YANDEX_WEATHER_API_KEY "
            "(инструкция: https://yandex.ru/dev/weather/)."
        )
        return False
    except ValueError as e:
        print(f"Ошибка: {e}")
        print("\nПримеры корректных запросов:")
        print("- Великий Новгород -> 'Veliky Novgorod' или 'великий+новгород'")
        print("- Санкт-Петербург -> 'Saint Petersburg' или 'санкт+петербург'")
        return False


def main() -> None:
    """Точка входа: режим CLI, `serve` для Uvicorn или справка по использованию."""
    try:
        if len(sys.argv) == 2:
            if sys.argv[1] == "serve":
                reload_flag = os.environ.get("UVICORN_RELOAD", "true").lower() in (
                    "1",
                    "true",
                    "yes",
                )
                uvicorn.run(
                    "weather:app", host="0.0.0.0", port=8000, reload=reload_flag
                )
            else:
                city = sys.argv[1]
                while True:
                    success = asyncio.run(cli_weather(city))
                    if success:
                        break
                    if (
                        input("\nХотите попробовать другой город? (y/n): ")
                        .strip()
                        .lower()
                        != "y"
                    ):
                        break
                    city = input("Введите название города: ").strip()
        else:
            print("Использование:")
            print("\nПримеры корректных запросов:")
            print("  Санкт-Петербург -> 'Saint Petersburg' или 'санкт+петербург'")
            print("  Запуск FastAPI: python weather.py serve")
            print("  Запуск CLI: python weather.py <город>")
    except KeyboardInterrupt:
        print("\nЗавершение работы...")
        sys.exit(0)


if __name__ == "__main__":
    main()
