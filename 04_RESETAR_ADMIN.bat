@echo off
chcp 65001 >nul
setlocal enableextensions
cd /d "%~dp0"
echo ============================================
echo  EcoStock V10 - Resetar Admin
echo ============================================
echo.
set "RUNPY="
if exist ".venv\Scripts\python.exe" set "RUNPY=.venv\Scripts\python.exe"
if not defined RUNPY (py -3 --version >nul 2>&1 && set "RUNPY=py -3")
if not defined RUNPY (py --version >nul 2>&1 && set "RUNPY=py")
if not defined RUNPY (python --version >nul 2>&1 && set "RUNPY=python")
if not defined RUNPY (
  echo Python nao encontrado.
  pause
  exit /b 1
)
call %RUNPY% scripts\reset_admin.py
if errorlevel 1 (
  echo.
  echo Falhou. Confira se o MySQL/XAMPP esta ligado e se o banco ja foi criado.
  pause
  exit /b 1
)
echo.
echo Agora acesse com:
echo Usuario: admin
echo Senha: Admin@123
echo.
pause
