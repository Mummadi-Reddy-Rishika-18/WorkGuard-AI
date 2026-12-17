@echo off
cd /d "%~dp0"
if exist "venv\Scripts\python.exe" (
  "venv\Scripts\python.exe" manage.py generate_notifications
) else (
  python manage.py generate_notifications
)
