@echo off
chcp 65001 >nul
setlocal enableextensions
cd /d "%~dp0"
echo ============================================
echo  EcoStock V10 - RECRIAR BANCO LIMPO
echo ============================================
echo.
echo ATENCAO: isso APAGA o banco configurado no .env.
echo.
set /p CONFIRMA=Digite APAGAR para continuar: 
if /I not "%CONFIRMA%"=="APAGAR" (
  echo Operacao cancelada.
  pause
  exit /b 0
)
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
if not exist ".env" copy /y ".env.example" ".env" >nul
set ECOSTOCK_CONFIRM_DROP=SIM
call %RUNPY% scripts\recriar_banco.py
if errorlevel 1 (
  echo.
  echo Falhou. Confira se o MySQL/XAMPP esta ligado e se DB_USER/DB_PASSWORD no .env estao corretos.
  pause
  exit /b 1
)
echo.
echo Banco limpo pronto.
echo Login: admin
echo Senha: Admin@123
echo.
pause
