# Запуск и тесты

Памятка по запуску проекта, локальной разработке и проверкам. Все команды
выполняются из корня проекта, если не указано иное.

Корень проекта: `/home/max/diplom`.

## 1. Быстрый запуск через Docker

Нужны Docker Engine и Docker Compose v2. Проверка:

```bash
docker --version
docker compose version
```

Запуск на Linux, macOS, WSL или Git Bash:

```bash
cd /home/max/diplom
./start.sh
```

Запуск на Windows:

```bat
cd C:\path\to\diplom
.\start.cmd
```

То же самое вручную:

```bash
docker compose up -d --build --wait
```

После запуска:

| Сервис | Адрес |
| --- | --- |
| Приложение | http://localhost:5173 |
| API | http://localhost:8000/api/v1 |
| Swagger UI | http://localhost:8000/docs |
| Health-check | http://localhost:5173/health |

Демо-аккаунты:

| Роль | Email | Пароль |
| --- | --- | --- |
| Администратор | `admin@sportsclub.ru` | `Admin12345` |
| Тренер | `trainer@sportsclub.ru` | `Trainer12345` |
| Клиент | `client@sportsclub.ru` | `Client12345` |

Проверить состояние контейнеров и приложения:

```bash
docker compose ps
docker compose logs --tail=100 backend frontend db
curl -s http://localhost:5173/health
```

Ожидаемый ответ health-check:

```json
{"status":"ok","database":"ok","version":"1.0.0"}
```

Остановить проект:

```bash
docker compose down
```

Остановить и удалить данные PostgreSQL:

```bash
docker compose down -v
```

Пересобрать только frontend после изменений в интерфейсе:

```bash
docker compose up -d --build --wait frontend
```

Пересобрать только backend после изменений в API:

```bash
docker compose up -d --build --wait backend
```

Запуск на других портах:

```bash
FRONTEND_PORT=5174 BACKEND_PORT=8001 POSTGRES_PORT=5434 \
  docker compose up -d --build --wait
```

## 2. Локальный запуск без Docker

Нужны Python 3.12, Node.js 22+ и PostgreSQL. PostgreSQL можно поднять
контейнером:

```bash
cd /home/max/diplom
docker compose up -d db
```

### Backend

Создать окружение и установить зависимости:

```bash
cd /home/max/diplom
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt
```

Если окружение уже создано:

```bash
cd /home/max/diplom
source .venv/bin/activate
```

Применить миграции, загрузить демо-данные и запустить API:

```bash
cd /home/max/diplom/backend
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

Backend будет доступен на http://localhost:8000, Swagger UI —
на http://localhost:8000/docs.

### Frontend

Во втором терминале:

```bash
cd /home/max/diplom/frontend
npm install
cp .env.example .env
npm run dev
```

Frontend будет доступен на http://localhost:5173. Если порт занят
контейнером, остановите его:

```bash
cd /home/max/diplom
docker compose stop frontend
```

Или запустите Vite на другом порту:

```bash
cd /home/max/diplom/frontend
npm run dev -- --port 5174
```

### Windows PowerShell

Backend:

```powershell
cd C:\path\to\diplom
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements-dev.txt

cd backend
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

Frontend:

```powershell
cd C:\path\to\diplom\frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Если PowerShell блокирует активацию окружения:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## 3. Тесты backend

```bash
cd /home/max/diplom/backend
source ../.venv/bin/activate

pytest -q
```

Ожидаемый результат:

```text
21 passed, 1 skipped
```

Один тест пропускается без PostgreSQL. Это тест конкурентной записи на
последнее место.

Запустить один файл:

```bash
pytest -q tests/test_schedule.py
```

Запустить один тест:

```bash
pytest -q tests/test_schedule.py::test_capacity_limit
```

Подробный вывод:

```bash
pytest -vv
```

Линтер и форматирование:

```bash
ruff check .
ruff format --check .
```

Если окружение ещё не создано:

```bash
cd /home/max/diplom
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements-dev.txt
```

## 4. Тест конкурентной записи на PostgreSQL

Тест проверяет, что два одновременных запроса на последнее место не
превышают вместимость: один получает `201`, второй — `409`.

Сначала поднимите PostgreSQL:

```bash
cd /home/max/diplom
docker compose up -d db
```

Создайте отдельную тестовую базу:

```bash
docker compose exec db psql -U sports_club -d sports_club \
  -c "CREATE DATABASE sports_club_f11_test;"
```

Запустите тест:

```bash
cd /home/max/diplom/backend
TEST_POSTGRES_URL='postgresql+asyncpg://sports_club:sports_club@localhost:5433/sports_club_f11_test' \
  ../.venv/bin/pytest -q tests/test_concurrency.py
```

Ожидаемый результат:

```text
1 passed
```

Тест сам создаёт и удаляет таблицы в указанной базе. Используйте только
отдельную тестовую БД, имя которой содержит `test`. Не запускайте этот тест
против основной базы с рабочими данными.

Удалить тестовую базу после проверки:

```bash
cd /home/max/diplom
docker compose exec db psql -U sports_club -d sports_club \
  -c "DROP DATABASE IF EXISTS sports_club_f11_test;"
```

## 5. Тесты frontend

```bash
cd /home/max/diplom/frontend
npm install
```

Один прогон тестов:

```bash
npm run test:unit:run
```

Ожидаемый результат:

```text
45 passed
```

Watch-режим:

```bash
npm run test:unit
```

Один файл:

```bash
npm run test:unit:run -- src/router/__tests__/routes.spec.ts
```

Линтер, форматирование и production-сборка:

```bash
npm run lint
npm run format:check
npm run build
```

`npm run lint` запускает oxlint и ESLint с автоисправлением. Если нужно
только проверить код без изменений, используйте `npx oxlint .` и
`npx eslint .` без флага `--fix`.

## 6. Полная локальная проверка

```bash
cd /home/max/diplom

(cd backend && ../.venv/bin/pytest -q) && \
(cd backend && ../.venv/bin/ruff check .) && \
(cd backend && ../.venv/bin/ruff format --check .) && \
(cd frontend && npm run test:unit:run) && \
(cd frontend && npm run lint) && \
(cd frontend && npm run format:check) && \
(cd frontend && npm run build)
```

Тест на PostgreSQL запускается отдельно по инструкции из раздела 4.

## 7. Проверка запущенного приложения

```bash
cd /home/max/diplom

docker compose ps
curl -s http://localhost:5173/health
curl -s -o /dev/null -w 'GET / -> %{http_code}\n' http://localhost:5173/
curl -s -o /dev/null -w 'GET /login -> %{http_code}\n' http://localhost:5173/login
```

Проверка входа администратора через прокси frontend:

```bash
curl -s -X POST http://localhost:5173/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@sportsclub.ru","password":"Admin12345"}' \
  | jq '{token_type, expires_in, has_access: (.access_token != null)}'
```

Ожидаемый результат:

```json
{
  "token_type": "bearer",
  "expires_in": 1800,
  "has_access": true
}
```

## 8. Частые проблемы

| Проблема | Что сделать |
| --- | --- |
| `docker: command not found` | Установить Docker Engine или Docker Desktop |
| `Docker daemon is not running` | Запустить Docker Desktop или службу `docker` |
| `port is already allocated` | Остановить занявший порт процесс или изменить `FRONTEND_PORT`, `BACKEND_PORT`, `POSTGRES_PORT` в `.env` |
| `KeyError: 'ContainerConfig'` | Использовать `docker compose`, а не устаревший `docker-compose` v1 |
| `ModuleNotFoundError: app` | Запускать `pytest` из каталога `backend` |
| PostgreSQL-тест пропущен | Не задан `TEST_POSTGRES_URL` или в имени тестовой БД нет `test` |
| `npm ci` или `npm run build` падает | Проверить версию Node.js: нужна 22.18+ или 24.12+ |
| Frontend отвечает `502` или `401` | Проверить `docker compose ps` и логи backend/db |

## 9. Полезные ссылки

- [README.md](README.md) — описание проекта и API.
- [ROADMAP.md](ROADMAP.md) — этапы, решения и журнал прогресса.
- [docs/SUMMARY.md](docs/SUMMARY.md) — краткая выжимка.
- [docs/DETAILED.md](docs/DETAILED.md) — подробное описание архитектуры.
- [frontend/README.md](frontend/README.md) — особенности фронтенда.
