@echo off
cd /d "%~dp0"
set "ENV_OK="
if defined CAFETLU_ENV_FILE if exist "%CAFETLU_ENV_FILE%" set "ENV_OK=1"
if exist ".env" set "ENV_OK=1"
if defined APPDATA if exist "%APPDATA%\CafeTLU\.env" set "ENV_OK=1"
if not defined ENV_OK (
  echo Chua co tep .env. Sao chep .env.example thanh .env canh ung dung hoac trong %%APPDATA%%\CafeTLU\.env roi dien thong tin MySQL.
  pause
  exit /b 1
)
if not defined CAFETLU_HOST set "CAFETLU_HOST=127.0.0.1"
if not defined CAFETLU_PORT set "CAFETLU_PORT=8000"
set "HEALTH_URL=http://%CAFETLU_HOST%:%CAFETLU_PORT%/api/health/"
start "CafeTLU Server" /min "%~dp0CafeTLU-Server.exe"
set "READY="
for /l %%i in (1,1,30) do (
  if not defined READY (
    where curl >nul 2>nul
    if not errorlevel 1 (
      curl -s -f -o nul "%HEALTH_URL%" >nul 2>nul && set "READY=1"
    ) else (
      powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 '%HEALTH_URL%' | Out-Null; exit 0 } catch { exit 1 }" >nul 2>nul && set "READY=1"
    )
    if not defined READY timeout /t 1 /nobreak >nul
  )
)
if not defined READY (
  echo Khong ket noi duoc may chu CafeTLU sau 30 giay. Kiem tra MySQL, tep .env va cua so CafeTLU Server thu nho.
  pause
  exit /b 1
)
start "" "%~dp0CafeTLU.exe"
