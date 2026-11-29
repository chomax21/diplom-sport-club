@echo off
setlocal EnableExtensions
cd /d "%~dp0"

where docker >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Docker not found. Install Docker Desktop and start it.
    exit /b 1
)

rem Compose v2 is the "docker compose" command (with a space).
docker compose version >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Docker Compose v2 is not available.
    echo Use "docker compose" ^(v2^), not the legacy "docker-compose" v1.
    echo Check: docker compose version
    exit /b 1
)

docker info >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Docker daemon is not running. Start Docker Desktop.
    exit /b 1
)

echo Building and starting containers...
docker compose up -d --build --wait
if errorlevel 1 (
    echo.
    echo [ERROR] Startup failed. Recent logs:
    docker compose logs --tail=100
    exit /b 1
)

echo.
echo Ready. Application URLs:
echo   Frontend: http://localhost:5173
echo   API docs: http://localhost:8000/docs
echo   Health:   http://localhost:5173/health
echo.
echo If you changed ports in .env, use FRONTEND_PORT and BACKEND_PORT values.
endlocal
exit /b 0
