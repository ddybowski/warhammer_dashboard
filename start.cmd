@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Warhammer Painting Hub - start

echo === Warhammer Painting Hub ===

where docker >nul 2>&1
if errorlevel 1 (
  echo [BLAD] Nie znaleziono polecenia "docker". Zainstaluj Docker Desktop.
  pause & exit /b 1
)

docker info >nul 2>&1
if not errorlevel 1 goto dockerok
echo Docker nie dziala - uruchamiam Docker Desktop...
if exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
set /a tries=0
:waitdocker
timeout /t 3 /nobreak >nul
docker info >nul 2>&1
if not errorlevel 1 goto dockerok
set /a tries+=1
if %tries% geq 60 goto dockerfail
goto waitdocker
:dockerfail
echo [BLAD] Docker nie wystartowal w ciagu 3 minut.
pause
exit /b 1
:dockerok
echo Docker dziala.

if not exist .env (
  copy .env.example .env >nul
  echo Utworzono plik .env z .env.example
)

echo Buduje i uruchamiam kontenery (pierwszy raz moze potrwac kilka minut)...
docker compose up -d --build
if errorlevel 1 (
  echo [BLAD] docker compose up nie powiodl sie - zobacz komunikaty powyzej.
  pause & exit /b 1
)

echo Czekam, az API bedzie gotowe...
set /a tries=0
:waitapi
timeout /t 3 /nobreak >nul
curl -fs http://localhost:8001/api/health/ >nul 2>&1
if not errorlevel 1 goto apiok
set /a tries+=1
if %tries% geq 60 goto apifail
goto waitapi
:apifail
echo [BLAD] API nie odpowiada. Logi:
docker compose logs --tail 50 api
pause
exit /b 1
:apiok

echo.
echo  Gotowe!
echo  API / Swagger : http://localhost:8001/api/docs/
echo  Panel admina  : http://localhost:8001/admin/   (admin@example.com / admin)
echo  Baza (Adminer): http://localhost:8081          (warhammer / warhammer)
echo  Zdjecia MinIO : http://localhost:9001          (minio / minio12345)
echo  Maile Mailpit : http://localhost:8025
echo.
start "" http://localhost:8001/api/docs/
echo Logi API (Ctrl+C zamyka podglad, kontenery dzialaja dalej):
docker compose logs -f api
