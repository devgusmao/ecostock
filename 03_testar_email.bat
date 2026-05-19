@echo off
chcp 65001 >nul
setlocal enableextensions
cd /d "%~dp0"

set "RUNPY="
if exist ".venv\Scripts\python.exe" set "RUNPY=.venv\Scripts\python.exe"
if not defined RUNPY (
  py -3 --version >nul 2>&1 && set "RUNPY=py -3"
)
if not defined RUNPY (
  py --version >nul 2>&1 && set "RUNPY=py"
)
if not defined RUNPY (
  python --version >nul 2>&1 && set "RUNPY=python"
)
if not defined RUNPY (
  echo Python nao encontrado.
  pause
  exit /b 1
)

echo ================================
echo  EcoStock v9 - Teste de Email
echo ================================
echo.
echo Antes de testar, confira o .env:
echo MAIL_USERNAME, MAIL_PASSWORD, MAIL_DEFAULT_SENDER e ADMIN_EMAIL
echo.
call %RUNPY% scripts\testar_email.py
echo.
pause
