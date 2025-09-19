@echo off
setlocal enableextensions
cd /d "%~dp0"

:: --- Ensure packages are recognized ---
if not exist "tabs\__init__.py" (type nul > "tabs\__init__.py")
if not exist "common\__init__.py" (type nul > "common\__init__.py")

:: --- Kill any running instance ---
taskkill /IM "IMTE-Logger.exe" /F 2>nul

:: --- Make sure old EXE is gone (AV can lock briefly) ---
set "_EXE=dist\IMTE-Logger.exe"
set /a _RETRY=0
:wait_unlock
if exist "%_EXE%" (
  del /f /q "%_EXE%" >nul 2>&1
  if exist "%_EXE%" (
    set /a _RETRY+=1
    if %_RETRY% GEQ 20 (
      echo WARN: Could not delete "%_EXE%". Continuing anyway...
      goto after_unlock
    )
    >nul 2>&1 ping 127.0.0.1 -n 2
    goto wait_unlock
  )
)
:after_unlock

:: --- Clean build artifacts ---
rmdir /S /Q build 2>nul
rmdir /S /Q dist 2>nul

:: --- Ensure Python available ---
where python >nul 2>&1
if errorlevel 1 (
  echo ERROR: Python not found on PATH.
  pause
  exit /b 1
)

for /f "delims=" %%A in ('python -c "import platform;print(platform.architecture()[0])"') do set PY_BITS=%%A
echo Python bitness: %PY_BITS%
echo Installing/validating dependencies...

set PIP_DISABLE_PIP_VERSION_CHECK=1
python -m pip install --upgrade pip
if errorlevel 1 (
  echo WARN: pip upgrade failed. Continuing...
)

python -m pip install pyodbc
if errorlevel 1 (
  echo ERROR: Failed to install pyodbc into this environment.
  echo Try:  python -m pip install --user pyodbc
  pause
  exit /b 1
)

:: --- Check ODBC drivers using a temporary Python script (CMD-safe) ---
set "_TMPPY=%TEMP%\_odbc_check_%RANDOM%.py"
> "%_TMPPY%" echo import sys
>>"%_TMPPY%" echo try:
>>"%_TMPPY%" echo ^    import pyodbc
>>"%_TMPPY%" echo ^    ds = pyodbc.drivers()
>>"%_TMPPY%" echo ^    print("pyodbc OK. Drivers:", "; ".join(ds) if ds else "(none found)")
>>"%_TMPPY%" echo except Exception as e:
>>"%_TMPPY%" echo ^    print("pyodbc import failed:", e)
python "%_TMPPY%"
del "%_TMPPY%" 2>nul

echo.
echo NOTE: If 'Microsoft Access Driver (*.mdb, *.accdb)' is NOT listed above,
echo       install the Microsoft Access Database Engine 2016 Redistributable
echo       that matches Python bitness shown as '%PY_BITS%'.

:: --- Patch IMTE-Logger.spec to include 'pyodbc' in hiddenimports ---
if not exist "IMTE-Logger.spec" (
  echo ERROR: IMTE-Logger.spec not found in this folder.
  pause
  exit /b 1
)

set "_PATCH=%TEMP%\_patch_spec_pyodbc_%RANDOM%.py"
> "%_PATCH%" echo import io, re, sys, shutil, os
>>"%_PATCH%" echo p = "IMTE-Logger.spec"
>>"%_PATCH%" echo bak = p + ".bak"
>>"%_PATCH%" echo s = open(p,"r",encoding="utf-8",errors="replace").read()
>>"%_PATCH%" echo if "pyodbc" in s:
>>"%_PATCH%" echo ^    print("Spec already mentions pyodbc - no change.")
>>"%_PATCH%" echo ^    sys.exit(0)
>>"%_PATCH%" echo if "hiddenimports" in s:
>>"%_PATCH%" echo ^    s = re.sub(r"hiddenimports\s*=\s*\[", "hiddenimports=['pyodbc', ", s, count=1)
>>"%_PATCH%" echo else:
>>"%_PATCH%" echo ^    s = re.sub(r"Analysis\(", "Analysis(hiddenimports=['pyodbc'], ", s, count=1)
>>"%_PATCH%" echo open(bak,"w",encoding="utf-8").write(s)
>>"%_PATCH%" echo shutil.copyfile(bak, p)
>>"%_PATCH%" echo print("Updated spec to include pyodbc (backup at IMTE-Logger.spec.bak)")
python "%_PATCH%"
del "%_PATCH%" 2>nul

:: --- Build using your .spec (no --hidden-import with spec) ---
echo.
echo Building EXE...
python -m PyInstaller "IMTE-Logger.spec" --clean
if errorlevel 1 (
  echo Build failed. See output above.
  pause
  exit /b 1
)

:: --- Launch ---
if not exist "dist\IMTE-Logger.exe" (
  echo ERROR: Build finished but EXE not found in .\dist
  pause
  exit /b 1
)

start "" "dist\IMTE-Logger.exe"
endlocal
