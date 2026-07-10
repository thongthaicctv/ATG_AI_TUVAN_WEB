@echo off
title OpenClaw Review Client - ATG
echo Running OpenClaw Review Client...
if exist .venv\Scripts\python.exe (
    .venv\Scripts\python.exe scripts\openclaw_review_client.py
) else (
    python scripts\openclaw_review_client.py
)
pause
