@echo off
setlocal EnableExtensions
cd /d %~dp0

:: Choose Python
where py >nul 2>nul && ( set "PY=py -3" ) || ( set "PY=python" )

:: Ensure venv exists; if not, offer automatic setup
if not exist ".venv\Scripts\python.exe" (
  echo [!] No virtual environment found. Creating one and installing requirements...
  %PY% -m venv .venv
  if exist ".venv\Scripts\activate" call .venv\Scripts\activate
  %PY% -m pip install --upgrade pip
  if exist "requirements_all.txt" (
    %PY% -m pip install -r requirements_all.txt
  ) else (
    %PY% -m pip install pandas openpyxl matplotlib
  )
) else (
  call .venv\Scripts\activate
)

:menu
echo.
echo ==== SIPOC Suite Menu ====
echo 1) Launch SIPOC Studio Plus
echo 2) Launch SIPOC Studio Lean
echo 3) Start Hermes Bridge
echo 4) Run File Audit
echo 5) Open Master Workbook
echo 6) Doctor (Environment Check)
echo 7) Patch Release
echo 8) Repair/Install Environment
echo 9) Stop Hermes Bridge
echo 0) Exit
set /p choice="Select: "
if "%choice%"=="1" goto plus
if "%choice%"=="2" goto lean
if "%choice%"=="3" goto hermes
if "%choice%"=="4" goto audit
if "%choice%"=="5" goto openwb
if "%choice%"=="6" goto doctor
if "%choice%"=="7" goto patch
if "%choice%"=="8" goto repair
if "%choice%"=="9" goto stophermes
if "%choice%"=="0" exit /b 0
goto menu

:plus
%PY% sipoc_studio_plus.py
goto menu

:lean
%PY% sipoc_studio_lean.py
goto menu

:hermes
:: Start bridge in a separate window so the menu returns immediately
start "HERMES_BRIDGE" %PY% hermes_bridge.py --config hermes_config.json
echo [i] Hermes bridge started in a new window titled HERMES_BRIDGE.
goto menu

:stoph ermes
:stophermes
echo Attempting to stop Hermes bridge windows...
taskkill /FI "WINDOWTITLE eq HERMES_BRIDGE" >nul 2>&1
taskkill /FI "WINDOWTITLE eq HERMES BRIDGE" >nul 2>&1
echo [i] If it was running, it should be stopped now.
goto menu

:audit
%PY% file_audit.py
goto menu

:openwb
start "" "Master_SIPOC_v0.5.xlsx"
goto menu

:doctor
%PY% doctor.py
goto menu

:patch
%PY% patch_release.py --bump patch --note "Routine patch"
goto menu

:repair
echo === Repair / Install Environment ===
%PY% -m pip install --upgrade pip
if exist "requirements_all.txt" (
  %PY% -m pip install -r requirements_all.txt
) else (
  %PY% -m pip install pandas openpyxl matplotlib
)
echo [OK] Repair complete.
goto menu
