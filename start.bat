@echo off
setlocal
set "PY=%~dp0bin\python\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" "%~dp0src\main.py"
if errorlevel 1 pause
