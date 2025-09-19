@echo off
taskkill /IM "IMTE-Logger.exe" /F /T 2>nul
taskkill /IM "python.exe" /F /T 2>nul
cd /d "%~dp0"
python -X dev app.py
pause
