#!/usr/bin/env sh
# Запуск проекта в Docker на Linux, macOS, WSL и Git Bash.
set -eu

cd "$(dirname "$0")"

if ! command -v docker >/dev/null 2>&1; then
    echo "Ошибка: Docker не найден. Установите Docker Engine или Docker Desktop." >&2
    exit 1
fi

# Требуется именно Compose v2: команда "docker compose" (с пробелом).
if ! docker compose version >/dev/null 2>&1; then
    echo "Ошибка: Docker Compose v2 недоступен." >&2
    echo "Используйте 'docker compose', а не устаревший 'docker-compose' v1." >&2
    echo "Проверка: docker compose version" >&2
    exit 1
fi

if ! docker info >/dev/null 2>&1; then
    echo "Ошибка: Docker daemon недоступен. Запустите Docker Desktop или службу Docker." >&2
    exit 1
fi

echo "Сборка и запуск контейнеров..."
docker compose up -d --build --wait

echo
echo "Готово. Приложение доступно по адресам:"
echo "  Frontend: http://localhost:5173"
echo "  API docs: http://localhost:8000/docs"
echo "  Health:   http://localhost:5173/health"
echo
echo "Если порты изменены в .env, используйте значения FRONTEND_PORT и BACKEND_PORT."
