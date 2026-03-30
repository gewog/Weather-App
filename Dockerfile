FROM python:3.13-slim

WORKDIR /app

ENV UVICORN_RELOAD=0
ENV PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir poetry \
    && poetry config virtualenvs.create false

COPY pyproject.toml poetry.lock ./

RUN poetry install --no-interaction --no-ansi --no-root

COPY . .

CMD ["python", "weather.py", "serve"]
