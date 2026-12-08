@echo off
cd /d "%~dp0"
docker compose down
echo Zatrzymano. Dane bazy zostaja (pelny reset: docker compose down -v).
pause
