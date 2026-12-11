@echo off
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8766
) else (
    python -m uvicorn backend.main:app --host 127.0.0.1 --port 8766
)

if errorlevel 1 echo Backend stopped with an error.
pause
