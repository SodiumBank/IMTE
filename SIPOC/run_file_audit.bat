@echo off
setlocal
cd /d %~dp0
where py >nul 2>nul && ( set PY=py ) || ( set PY=python )
%PY% -3 file_audit.py
