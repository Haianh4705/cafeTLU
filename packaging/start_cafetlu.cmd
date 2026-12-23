@echo off
cd /d "%~dp0"
if not exist ".env" (
  echo Chua co tep .env. Sao chep .env.example thanh .env roi dien thong tin MySQL, sau do chay lai.
  pause
  exit /b 1
)
start "CafeTLU Server" /min "%~dp0CafeTLU-Server.exe"
timeout /t 2 /nobreak >nul
start "" "%~dp0CafeTLU.exe"
