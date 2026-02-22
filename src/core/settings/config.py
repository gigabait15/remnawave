"""Конфигурация приложения через переменные окружения."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения из .env.

    Attributes:
        DB_HOST: Хост PostgreSQL.
        DB_PORT: Порт PostgreSQL.
        DB_USER: Пользователь БД.
        DB_PASSWORD: Пароль БД.
        DB_NAME: Имя базы данных.
        DB_URL: Полный URL подключения (async).
        DB_ECHO: Включить эхо SQL в лог.
        REMNAWAVE_BASE_URL: Базовый URL API RemnaWave.
        REMNAWAVE_TOKEN: Токен авторизации RemnaWave.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str
    DB_URL: str
    DB_ECHO: bool = False

    REMNAWAVE_BASE_URL: str
    REMNAWAVE_TOKEN: str


settings = Settings()
