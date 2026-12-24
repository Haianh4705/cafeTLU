@echo off
cd /d "%~dp0"
if not exist ".env" (
  echo Chua co tep .env. Sao chep .env.example thanh .env roi dien thong tin MySQL, sau do chay lai.
  pause
  exit /b 1
)
start "CafeTLU Server" /min "%~dp0CafeTLU-Server.exe"
set "READY="
for /l %%i in (1,1,30) do (
  if not defined READY (
    where curl >nul 2>nul
    if not errorlevel 1 (
      curl -s -f -o nul http://127.0.0.1:8000/api/health/ >nul 2>nul && set "READY=1"
    ) else (
      powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 http://127.0.0.1:8000/api/health/ | Out-Null; exit 0 } catch { exit 1 }" >nul 2>nul && set "READY=1"
    )
    if not defined READY timeout /t 1 /nobreak >nul
  )
)
if not defined READY (
  echo Khong ket noi duoc may chu CafeTLU sau 30 giay. Kiem tra MySQL, tep .env va cua so CafeTLU Server thu nho.
  pause
)
start "" "%~dp0CafeTLU.exe"
