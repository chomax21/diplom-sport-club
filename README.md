# Информационная система спортивного клуба

REST API и адаптивный SPA-интерфейс для информационной системы спортивного
клуба: клиенты, тренеры, абонементы, расписание групповых тренировок, запись
и посещаемость, платежи и отчётность.

## Документация

- [Запуск и тесты](RUN_AND_TEST.md) — быстрый старт, локальная разработка и проверки.
- [Краткая выжимка](docs/SUMMARY.md) — основные функции, стек и сценарий работы.
- [Подробное описание](docs/DETAILED.md) — архитектура, роли, процессы, API и модель данных.

## Стек backend

| Компонент | Технология |
| --- | --- |
| Язык | Python 3.12 |
| Web-фреймворк | FastAPI |
| ORM | SQLAlchemy 2.x (async) + asyncpg |
| СУБД | PostgreSQL 16 |
| Миграции | Alembic |
| Валидация и настройки | Pydantic 2 / pydantic-settings |
| Аутентификация | JWT (PyJWT), Argon2 (pwdlib) |
| Контейнеризация | Docker Compose |
| Тесты и линт | pytest, pytest-asyncio, httpx, aiosqlite, ruff |

## Возможности

- **Аутентификация и роли**: регистрация клиента, вход по email и паролю,
  JWT access/refresh-токены, роли `ADMIN`, `TRAINER`, `CLIENT`, блокировка
  учётных записей.
- **Клиенты и тренеры**: профили, привязанные к учётным записям; управление
  администратором.
- **Абонементы**: справочник видов, покупка клиентом или администратором,
  оплата через mock-провайдера или наличными (только администратор), отмена
  и возврат платежа.
- **Расписание**: залы и групповые тренировки, проверка занятости тренера
  и зала, контроль вместимости.
- **Запись и посещаемость**: запись на тренировку и отмена, запрет
  пересекающихся записей, учёт остатка посещений с учётом будущих записей,
  отметка посещения или неявки, списание визита.
- **Платежи**: история платежей, детали, возвраты; провайдер выбирается
  настройкой `PAYMENT_PROVIDER`.
- **Отчёты**: посещаемость (администратор и тренер) и выручка
  (только администратор).
- **Служебное**: health-check с проверкой БД, OpenAPI-схема, Swagger UI.

## Быстрый старт (Docker)

Проект одинаково запускается на Linux, macOS и Windows. На Windows нужен
Docker Desktop в режиме Linux containers (включён по умолчанию) с Compose v2,
на Linux — Docker Engine и плагин `docker-compose-plugin`.

> Используется команда **`docker compose`** (с пробелом). Устаревший
> `docker-compose` v1 несовместим с современным Docker Engine и падает с
> `KeyError: 'ContainerConfig'`; проект его не поддерживает.

Проверка окружения:

```bash
docker --version
docker compose version
```

### Linux / macOS / WSL / Git Bash

```bash
./start.sh
```

Скрипт проверит Docker и Compose v2, соберёт образы и дождётся статуса
`healthy`. Если после клонирования потерян бит выполнения:
`chmod +x start.sh`.

### Windows (PowerShell или cmd)

```bat
.\start.cmd
```

В PowerShell указывайте `.\` перед именем файла — текущий каталог не входит
в `PATH` по умолчанию. В cmd команда `start.cmd` тоже работает.

Тот же сценарий: проверка Docker Desktop и Compose v2, сборка и ожидание
health-check. При ошибке скрипт выведет последние логи контейнеров.

### Запуск вручную (обе платформы)

```bash
docker compose up -d --build --wait
```

`.env` не обязателен: compose использует значения по умолчанию. Скопируйте
шаблон, если нужно изменить порты или `SECRET_KEY`:

```bash
# Linux / macOS / Git Bash
cp .env.example .env
```

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

```bat
rem Windows cmd
copy .env.example .env
```

После сборки приложение доступно по адресу **http://localhost:5173**.
Frontend-контейнер раздаёт SPA через nginx и проксирует `/api/` и `/health`
на backend, поэтому браузеру не нужен отдельный адрес API.

Миграции и seed выполняются в команде сервиса `backend` при каждом старте.
Seed идемпотентен; при необходимости его можно запустить повторно:

```bash
docker compose exec backend python -m app.seed
```

Проверка работоспособности:

```bash
curl http://localhost:8000/health
# {"status":"ok","database":"ok","version":"1.0.0"}

curl http://localhost:5173/health
# тот же ответ через nginx
```

В Windows PowerShell используйте `curl.exe`: встроенный `curl` является
алиасом `Invoke-WebRequest` и не поддерживает те же флаги.

Сервисы:

- Frontend — http://localhost:5173
- API — http://localhost:8000
- Swagger UI — http://localhost:8000/docs
- ReDoc — http://localhost:8000/redoc
- OpenAPI — http://localhost:8000/openapi.json
- Adminer (профиль `tools`) — `docker compose --profile tools up -d`, затем
  http://localhost:8080

Порты можно изменить в `.env`: `FRONTEND_PORT`, `BACKEND_PORT`,
`POSTGRES_PORT`, `ADMINER_PORT`.

Остановка:

```bash
docker compose down          # без удаления данных
docker compose down -v       # вместе с томом PostgreSQL
```

### Если запуск не удался

- `KeyError: 'ContainerConfig'` или traceback Python из
  `/usr/bin/docker-compose` — вызвана устаревшая команда `docker-compose` v1.
  Используйте `docker compose` (v2), `./start.sh` или `.\start.cmd`.
- `docker: command not found` или `Docker daemon is not running` — запустите
  Docker Desktop (Windows/macOS) либо службу `docker` (Linux).
- `port is already allocated` — измените `FRONTEND_PORT`, `BACKEND_PORT` или
  `POSTGRES_PORT` в `.env`.
- Ошибки вида `\r: not found` в shell-скриптах — CRLF-окончания строк.
  В репозитории включён `.gitattributes`; выполните повторный checkout или
  `git add --renormalize .`.
- Если контейнер не стал `healthy`, посмотрите логи:
  `docker compose logs --tail=100`.

## Демо-данные

Скрипт `app.seed` идемпотентен: повторный запуск не создаёт дубликаты.
Он добавляет виды абонементов, залы, тренировки, абонемент и платёж клиента.

| Роль | Email | Пароль |
| --- | --- | --- |
| Администратор | `admin@sportsclub.ru` | `Admin12345` |
| Тренер | `trainer@sportsclub.ru` | `Trainer12345` |
| Клиент | `client@sportsclub.ru` | `Client12345` |

Пример входа и запроса с токеном:

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@sportsclub.ru","password":"Admin12345"}' \
  | jq -r .access_token)

curl -s http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer $TOKEN"
```

В Swagger UI удобнее использовать кнопку **Authorize** и эндпоинт
`POST /api/v1/auth/token` (OAuth2 password flow).

## Локальная разработка

Требуется Python 3.12 и запущенный PostgreSQL (можно только контейнер `db`).

### Linux / macOS

```bash
docker compose up -d db

python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt

cd backend
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

### Windows (PowerShell)

```powershell
docker compose up -d db

py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements-dev.txt

cd backend
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

Если PowerShell блокирует активацию окружения, разрешите локальные скрипты
для текущего пользователя:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Если в системе не установлен пакет `python3-venv` и `venv` создаётся без pip:

```bash
python3 -m venv --without-pip .venv
python3 -m pip --python .venv install -r backend/requirements-dev.txt
```

Настройки читаются из корневого `.env` (пути `../.env` и `.env` относительно
рабочего каталога `backend`). По умолчанию БД доступна на `localhost:5433`.

## Миграции

```bash
cd backend
alembic upgrade head                          # применить все миграции
alembic revision --autogenerate -m "..."      # создать новую миграцию
alembic downgrade -1                          # откатить последнюю
```

## Тесты и качество кода

```bash
cd backend
pytest -q                  # 21 тест, PostgreSQL-тест пропускается без TEST_POSTGRES_URL
ruff check .               # линтер
ruff format --check .      # проверка форматирования
```

Тесты используют in-memory SQLite (`aiosqlite`) и не требуют запущенного
PostgreSQL. Покрыты сценарии аутентификации и ролей, покупки и возврата
абонемента, записи на тренировку, лимита мест, пересечений, списания
посещения и отчётов. Проверка гонок запускается отдельно на тестовой БД:

```bash
TEST_POSTGRES_URL='postgresql+asyncpg://sports_club:sports_club@localhost:5433/sports_club_test' \
  pytest -q tests/test_concurrency.py
```

Запись, отмена и изменение тренировки выполняются под блокировками строк
`SELECT ... FOR UPDATE`. Параллельные запросы на последнее место получают
один `201` и один `409`, а вместимость не превышается.

## Основные эндпоинты

Все прикладные маршруты имеют префикс `/api/v1`.

| Метод и путь | Назначение | Доступ |
| --- | --- | --- |
| `POST /auth/register` | Регистрация клиента | все |
| `POST /auth/login` | Вход по email и паролю | все |
| `POST /auth/token` | Вход для Swagger (OAuth2) | все |
| `POST /auth/refresh` | Обновление пары токенов | все |
| `GET /auth/me` | Текущий пользователь | авторизованные |
| `GET/POST/PATCH/DELETE /users` | Управление учётными записями | администратор |
| `GET /clients`, `GET /clients/me` | Профили клиентов | staff / клиент |
| `GET/POST/PATCH /trainers` | Профили тренеров | staff / администратор |
| `GET/POST/PATCH /membership-types` | Виды абонементов | все / администратор |
| `POST /memberships/purchase` | Покупка абонемента | клиент / администратор |
| `POST /memberships/{id}/cancel` | Отмена абонемента | клиент / администратор |
| `GET/POST/PATCH/DELETE /rooms` | Залы | все / администратор |
| `GET/POST/PATCH /sessions` | Расписание тренировок | все / staff |
| `GET /sessions/{id}/enrollments` | Записи на тренировку | staff |
| `POST /sessions/{id}/enrollments` | Запись на тренировку | клиент / администратор |
| `POST /enrollments/{id}/attend` | Отметить посещение | staff |
| `POST /enrollments/{id}/no-show` | Отметить неявку | staff |
| `GET /payments` | История платежей | клиент / администратор |
| `POST /payments/{id}/refund` | Возврат платежа | администратор |
| `GET /reports/attendance` | Отчёт по посещаемости | staff |
| `GET /reports/revenue` | Отчёт по выручке | администратор |
| `GET /health` | Проверка API и БД | без префикса |

## Бизнес-правила

- Записаться можно только при наличии действующего абонемента на дату
  тренировки.
- Число активных будущих записей не может превышать остаток посещений
  абонемента.
- Нельзя записаться на две пересекающиеся по времени тренировки.
- Вместимость тренировки не может превышать вместимость зала; тренер и зал
  не могут быть заняты в одно время.
- Отметка посещения списывает один визит, неявка визит не списывает.
- Возврат возможен только по успешному платежу и только если по абонементу
  ещё нет посещений; возврат отменяет абонемент.

## Платёжный провайдер

По умолчанию используется `MockPaymentProvider`: платежи всегда успешны,
но проходят полный жизненный цикл и сохраняют «сырой» ответ в
`Payment.extra`. Наличные оформляются администратором вручную.

Чтобы подключить реальный шлюз (ЮKassa, CloudPayments и т.п.), нужно:

1. Реализовать интерфейс `PaymentProvider` из
   `app/integrations/payments/base.py`.
2. Зарегистрировать класс в `_PROVIDERS`
   (`app/integrations/payments/factory.py`).
3. Указать имя провайдера в `PAYMENT_PROVIDER`.

## Переменные окружения

| Переменная | По умолчанию | Назначение |
| --- | --- | --- |
| `POSTGRES_DB` | `sports_club` | Имя базы данных |
| `POSTGRES_USER` | `sports_club` | Пользователь PostgreSQL |
| `POSTGRES_PASSWORD` | `sports_club` | Пароль PostgreSQL |
| `POSTGRES_PORT` | `5433` | Порт PostgreSQL на хосте |
| `BACKEND_PORT` | `8000` | Порт API на хосте |
| `ADMINER_PORT` | `8080` | Порт Adminer на хосте |
| `DATABASE_URL` | `postgresql+asyncpg://...@localhost:5433/sports_club` | Строка подключения |
| `ENVIRONMENT` | `development` | Окружение; в `production` требуется стойкий `SECRET_KEY` |
| `DEBUG` | `false` | Режим отладки |
| `SECRET_KEY` | — | Ключ подписи JWT, обязателен в production |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Время жизни access-токена |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Время жизни refresh-токена |
| `CORS_ORIGINS` | `["http://localhost:5173", ...]` | Разрешённые Origin'ы (JSON-массив) |
| `PAYMENT_PROVIDER` | `mock` | Платёжный провайдер |
| `DEFAULT_CURRENCY` | `RUB` | Валюта платежей |

Файл `.env` не попадает в git (см. `.gitignore`); шаблон — `.env.example`.

## Структура проекта

```text
.
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/       # HTTP-слой: роутеры и зависимости
│   │   ├── core/                   # настройки, БД, безопасность, ошибки
│   │   ├── integrations/payments/  # PaymentProvider и mock-реализация
│   │   ├── models/                 # SQLAlchemy-модели
│   │   ├── schemas/                # Pydantic-схемы
│   │   ├── services/               # бизнес-логика
│   │   ├── main.py                 # сборка FastAPI-приложения
│   │   └── seed.py                 # демо-данные
│   ├── alembic/                    # миграции
│   ├── tests/                      # pytest-тесты
│   ├── Dockerfile
│   ├── pyproject.toml              # настройки ruff и pytest
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/
│   │   ├── api/                    # Axios-клиент, auth, расписание, типы, ошибки
│   │   ├── app/                    # Pinia и QueryClient
│   │   ├── components/             # layout, auth-shell, feedback и UI-компоненты
│   │   ├── composables/            # общие composables
│   │   ├── features/schedule/      # карточки, форма тренировки, queries
│   │   ├── lib/                    # роли, права, даты, cn и утилиты
│   │   ├── router/                 # маршруты, навигация, meta и guard'ы
│   │   ├── stores/                 # Pinia: auth и toasts
│   │   ├── views/                  # вход, регистрация и рабочие экраны панели
│   │   └── assets/                 # Tailwind и дизайн-токены
│   ├── Dockerfile                  # production-сборка frontend
│   ├── nginx.conf                  # статика и прокси API
│   ├── .env.example                # VITE_API_URL
│   ├── README.md
│   └── package.json
├── docs/
│   ├── DETAILED.md                 # подробное описание системы
│   └── SUMMARY.md                  # краткая выжимка
├── docker-compose.yml
├── start.sh                        # запуск на Linux/macOS/WSL/Git Bash
├── start.cmd                       # запуск на Windows (PowerShell/cmd)
├── .gitattributes                  # единые окончания строк
├── .env.example
├── README.md
└── ROADMAP.md
```

## Доменная модель

`User` — учётная запись с ролью; `ClientProfile` и `TrainerProfile` —
профили, связанные с пользователем. `MembershipType` описывает вид
абонемента, `Membership` — оформленный абонемент клиента. `Room` и
`TrainingSession` образуют расписание, `Enrollment` — запись клиента на
тренировку, `Attendance` — факт посещения. `Payment` хранит платёж, его
статус, провайдера и внешний идентификатор.

## Frontend

Адаптивный SPA на Vue 3 + TypeScript + Vite. Завершены этапы F0–F11:
layout и навигация, API-клиент с обработкой ошибок, TanStack Query,
toast-уведомления, вход и регистрация, восстановление сессии, автоматическое
обновление токена и ролевые guard'ы. Добавлен рабочий раздел
расписания: фильтры, карточки, детальная страница, создание и отмена
тренировок, запись клиента, список записавшихся и отметки посещаемости.
Раздел абонементов включает каталог, покупку через mock-провайдера, отмену,
историю платежей, детали операции и возврат с отменой абонемента. Админ
управляет видами абонементов на отдельной странице. Справочники включают
карточки клиентов с поиском и редактированием, профили тренеров, CRUD залов
и управление пользователями с ролями и блокировкой доступа. Дашборды
адаптированы под роль, а отчёты по посещаемости и выручке содержат фильтры
периода, графики Chart.js, табличные дубли, пустые состояния и экспорт CSV.

Интерфейс проверен на ширинах 360–1440 px, соответствует WCAG 2.1/2.2 AA
(axe-core — 0 нарушений), поддерживает клавиатурную навигацию, skip-link,
возврат фокуса из модальных окон и `prefers-reduced-motion`. Lighthouse
accessibility — 100 для страницы входа, дашборда и отчётов.

Для показа или тестирования достаточно выполнить `./start.sh` (Linux/macOS)
или `.\start.cmd` (Windows) — либо вручную `docker compose up -d --build
--wait`: PostgreSQL, API и собранный frontend запустятся вместе, миграции и
демо-данные применятся автоматически. Nginx раздаёт SPA и проксирует API,
поэтому приложение открывается по одному адресу.

После запуска корень `/` ведёт в `/app`: авторизованный пользователь видит
дашборд, гость попадает на `/login`. Демо-аккаунты описаны в разделе
«Демо-данные»; меню и маршруты автоматически ограничиваются ролью
пользователя. Расписание доступно по адресу
http://localhost:5173/app/schedule, абонементы —
http://localhost:5173/app/memberships, платежи —
http://localhost:5173/app/payments, клиенты —
http://localhost:5173/app/clients, тренеры —
http://localhost:5173/app/trainers, залы — http://localhost:5173/app/rooms,
пользователи — http://localhost:5173/app/users, отчёты —
http://localhost:5173/app/reports.

```bash
cd frontend
npm install
cp .env.example .env   # при необходимости измените VITE_API_URL
npm run dev
```

Приложение откроется на http://localhost:5173. Подробности —
[frontend/README.md](frontend/README.md).

## План разработки

Поэтапный план фронтенда, критерии готовности и журнал прогресса —
[ROADMAP.md](ROADMAP.md).
