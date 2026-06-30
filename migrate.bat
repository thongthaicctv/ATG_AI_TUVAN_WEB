@echo off
title ATG AI TUVAN WEB - Migration

if not exist "%~dp0.env" (
    echo Missing .env file.
    echo Copy .env.example to .env and update DATABASE_URL before running migration.
    echo Example:
    echo copy .env.example .env
    pause
    exit /b 1
)

echo Running Alembic migration...
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" -m alembic upgrade head
) else (
    python -m alembic upgrade head
)

pause

