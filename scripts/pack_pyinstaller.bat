
@echo off
REM Build modular IMTE Logger
set SRC=%~dp0\..
pushd %SRC%
py -m PyInstaller --onefile --noconsole --name IMTE-Logger app.py
popd
echo Done.
