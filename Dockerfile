# remna_back — FastAPI + PostgreSQL
FROM python:3.12-slim

WORKDIR /app

# Установка uv для быстрой установки зависимостей
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Зависимости (кэшируем слой)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Код приложения и конфиг миграций
COPY . .
RUN uv sync --frozen --no-dev

# Entrypoint: ожидание БД, миграции, запуск приложения
COPY docker-entrypoint.sh /docker-entrypoint.sh
RUN chmod +x /docker-entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/docker-entrypoint.sh"]
CMD ["uv", "run", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
