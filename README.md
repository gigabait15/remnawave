# Remna Back — описание проекта

## Назначение

**Remna Back** — бэкенд-сервис для управления клиентами подписок, интегрированный с внешним API **RemnaWave**. Приложение хранит локальную копию клиентов в PostgreSQL и синхронизирует с RemnaWave операции создания, обновления, блокировки и удаления пользователей. Все действия над клиентами логируются в таблице операций.

Основные возможности:

- Создание клиента (пользователь в RemnaWave + запись в БД).
- Удаление клиента (в RemnaWave и в БД).
- Получение списка клиентов и деталей пользователя из RemnaWave.
- Продление подписки (extend) с обновлением срока и статуса.
- Блокировка и разблокировка (disable/enable в RemnaWave).
- Получение URL страницы подписки и ротация подписки (revoke).
- Фоновая задача: блокировка клиентов с истёкшим сроком подписки (`expires_at`).
- Просмотр истории операций по клиенту.

---

## Стек

| Компонент      | Технология                          |
|----------------|-------------------------------------|
| Язык           | Python 3.12+                        |
| API            | FastAPI                             |
| БД             | PostgreSQL (асинхронный доступ)    |
| ORM            | SQLAlchemy 2 (async)                |
| Миграции       | Alembic                             |
| Внешний API    | RemnaWave (HTTP, Bearer token)      |
| HTTP-клиент    | httpx                               |
| Конфигурация   | pydantic-settings (.env)            |
| Логирование    | loguru (app.log, db.log, stdout)   |
| Запуск         | uvicorn                             |
| Тесты          | pytest, pytest-asyncio              |
| Линтинг/формат | ruff                                |
| Менеджер пакетов | uv                                |

---

## Структура проекта

```
remna_back/
├── src/
│   ├── main.py                 # Точка входа, FastAPI app, lifespan, фоновая задача
│   ├── api/
│   │   ├── router.py           # Роутер с префиксом /api
│   │   └── endpoints/
│   │       ├── clients.py      # Эндпоинты /api/clients/*
│   │       └── operations.py   # Эндпоинт /api/operations/client_id={uuid}
│   ├── app/
│   │   ├── clients/
│   │   │   ├── models.py       # SQLAlchemy-модель Client
│   │   │   ├── schemas.py      # Pydantic: ClientReadSchema, ClientCreateSchema, ClientUpdateSchema
│   │   │   ├── crud.py         # ClientCrud + get_all_user_for_expires_at
│   │   │   └── service.py     # ClientService (оркестрация RemnaWave + БД + операции)
│   │   └── operations/
│   │       ├── models.py       # SQLAlchemy-модель Operation
│   │       ├── schemas.py      # OperationReadSchema, OperationCreateSchema, OperationUpdateSchema
│   │       └── crud.py         # OperationCrud + get_all_operations_for_client
│   ├── core/
│   │   ├── database/
│   │   │   ├── models.py       # Base, BaseModel (id, created_at, updated_at)
│   │   │   ├── session.py     # DataBaseSession, get_session (FastAPI Depends)
│   │   │   ├── crud.py        # CRUDBase (get, get_list, create, update, delete, execute, create_multi)
│   │   │   └── alembic/       # Миграции
│   │   ├── enums.py           # ClientStatus, OperationAction
│   │   ├── schemas.py         # ResponseSchema, ResponseListSchema, BaseRead/Create/UpdateSchema
│   │   └── settings/
│   │       ├── config.py      # Settings (DB_*, REMNAWAVE_*)
│   │       └── logging.py     # loguru, db_logger, logger_decorator
│   └── remnawave/
│       ├── client.py          # RemnaClient (create_user, delete_user, get_user, update_user, disable/enable, revoke_subscription)
│       └── schemas.py         # RemnaUserCreateSchema, RemnaUserReadSchema, RemnaUserTrafficSchema
├── tests/
│   ├── conftest.py            # Фикстуры (mock_session, mock_remna_client, sample_client и т.д.)
│   └── test_client_service.py # Тесты ClientService
├── logs/                      # app.log, db.log (создаются при работе)
├── .env                       # Переменные окружения (не в git)
├── pyproject.toml
├── alembic.ini
├── Dockerfile                 # Образ приложения (Python 3.12, uv, entrypoint)
├── docker-compose.yml         # Сервисы db (PostgreSQL) + app
├── docker-entrypoint.sh       # Ожидание БД → alembic upgrade head → uvicorn
├── .dockerignore
├── README.md
└── README.md    # Этот файл
```

---

## Потоки данных

### Создание клиента

1. Запрос `POST /api/clients/` с телом `{ "username": "...", "days": 7 }`.
2. `ClientService.create_client` вызывает `RemnaClient.create_user(username, days)`.
3. При успешном ответе RemnaWave (200/201) в БД создаётся запись `Client` (remna_user_id, status, expires_at).
4. В таблицу `operations` пишется запись с action `create_client`, result SUCCESS.
5. В ответ возвращается `ClientReadSchema`.

### Блокировка по истечении срока

1. При старте приложения в `lifespan` запускается фоновая задача `task_block_users()`.
2. Она один раз вызывает `ClientService.task_block_users_for_expires_at()`.
3. Сервис через `ClientCrud.get_all_user_for_expires_at` получает клиентов с `expires_at < now()`.
4. Для каждого вызывается `change_status_client(client.id, False)` — disable в RemnaWave и обновление статуса в БД, запись операции.

### Остальные операции

- **Удаление**: удаление в БД, затем в RemnaWave, запись операции (result SUCCESS/FAILED в зависимости от status_code).
- **Обновление/продление**: PATCH в RemnaWave, обновление локальной записи, запись операции.
- **Блок/разблок**: POST disable/enable в RemnaWave, обновление статуса в БД, запись операции.
- **Конфиг подписки**: GET пользователя из RemnaWave, возврат `subscriptionUrl`.
- **Ротация подписки**: POST revoke в RemnaWave, возврат нового `subscriptionUrl`, запись операции.

---

## API (кратко)

Базовый префикс: **/api**.

| Метод | Путь | Описание |
|-------|------|----------|
| POST | /clients/ | Создать клиента (username, days) |
| GET | /clients/ | Список всех клиентов из БД |
| GET | /clients/{client_id} | Данные пользователя из RemnaWave |
| DELETE | /clients/{client_id} | Удалить клиента (RemnaWave + БД) |
| POST | /clients/{client_id}/extend?days= | Продлить подписку на N дней |
| POST | /clients/{client_id}/block | Блокировать (disable) |
| POST | /clients/{client_id}/unblock | Разблокировать (enable) |
| GET | /clients/{client_id}/config | URL страницы подписки |
| POST | /clients/{client_id}/config/rotate | Отозвать подписку, получить новый URL |
| GET | /operations/client_id={client_id} | Список операций по клиенту |

Формат ответов: `ResponseSchema[T]` или `ResponseListSchema[T]` с полями `message`, `data`, `status_code`. Документация: `/api/docs` (Swagger), `/api/redoc`.

---

## Переменные окружения (.env)

| Переменная | Описание |
|------------|----------|
| DB_HOST | Хост PostgreSQL |
| DB_PORT | Порт PostgreSQL |
| DB_USER | Пользователь БД |
| DB_PASSWORD | Пароль БД |
| DB_NAME | Имя базы данных |
| DB_URL | Полный async URL подключения (например `postgresql+asyncpg://user:pass@host:port/dbname`) |
| DB_ECHO | Эхо SQL в лог (true/false) |
| REMNAWAVE_BASE_URL | Базовый URL API RemnaWave |
| REMNAWAVE_TOKEN | Bearer-токен для RemnaWave |

Пример файла `.env` (скопируйте в корень проекта и подставьте свои значения):

```env
# PostgreSQL
DB_HOST=localhost
DB_PORT=5432
DB_USER=remna
DB_PASSWORD=remna_secret
DB_NAME=remna_db
DB_URL=postgresql+asyncpg://remna:remna_secret@localhost:5432/remna_db
DB_ECHO=false

# RemnaWave API
REMNAWAVE_BASE_URL=https://api.remnawave.example
REMNAWAVE_TOKEN=your_bearer_token_here
```

---

## Запуск и разработка

```bash
# Установка зависимостей (uv)
uv sync

# Линтинг и форматирование
uv run -m ruff check --fix . && uv run -m ruff format .

# Миграции
uv run -m alembic revision --autogenerate -m "описание"
uv run -m alembic upgrade head

# Запуск приложения
uv run -n python -m src.main
# или
uv run uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

Приложение будет доступно на `http://0.0.0.0:8000`, Swagger UI — `http://0.0.0.0:8000/api/docs`.

---

## Docker

Сборка и запуск через Docker Compose: контейнер **db** поднимает PostgreSQL и при первом старте создаёт базу по `POSTGRES_*`; контейнер **app** ждёт готовности БД, применяет миграции (`alembic upgrade head`) и запускает uvicorn.

В `.env` должны быть заданы `REMNAWAVE_BASE_URL` и `REMNAWAVE_TOKEN`. При необходимости задайте `DB_USER`, `DB_PASSWORD`, `DB_NAME` (по умолчанию: remna / remna_secret / remna_db).

```bash
# Сборка образов и запуск в foreground
docker compose up --build

# Запуск в фоне
docker compose up -d --build

# Остановка
docker compose down

# Остановка с удалением тома с данными БД
docker compose down -v

# Просмотр логов
docker compose logs -f
docker compose logs -f app

# Пересборка только app без кэша
docker compose build --no-cache app
docker compose up -d
```

API: `http://localhost:8000`, Swagger UI: `http://localhost:8000/api/docs`.

---

## Тесты

```bash
uv run pytest
```
---