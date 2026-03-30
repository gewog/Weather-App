from pydantic import BaseModel


class WeatherResponse(BaseModel):
    """Схема для ответа о погоде."""

    city: str
    temperature: float
    description: str
