@echo off
rem Запуски ЛР 2 з Gemini (потрібен GEMINI_API_KEY у kb-agent\.env)
cd /d "%~dp0\.."
uv run python scripts\run_real.py %*
