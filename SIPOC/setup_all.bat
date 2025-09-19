@echo off
setlocal
cd /d %~dp0
echo === Creating Python virtual environment (.venv) ===
where py >nul 2>nul && ( set PY=py -3 ) || ( set PY=python )
%PY% -m venv .venv
if errorlevel 1 (
  echo [X] Failed to create venv. Ensure Python 3 is installed.
  exit /b 1
)
call .venv\Scripts\activate
echo === Installing requirements ===
pip install --upgrade pip
pip install -r requirements_all.txt
if errorlevel 1 (
  echo [X] pip install failed.
  exit /b 1
)
echo.
echo [OK] Environment ready. To activate later: call .venv\Scripts\activate
echo You can now run run_menu.bat