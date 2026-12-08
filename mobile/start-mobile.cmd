@echo off
setlocal
cd /d "%~dp0"
title Warhammer Painting Hub - mobile

echo === Warhammer Painting Hub - aplikacja mobilna ===
echo.

where node >nul 2>&1
if errorlevel 1 goto nonode

rem --- 1. Adres IP komputera w sieci lokalnej ---
set "LAN_IP="
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -notmatch 'Loopback|vEthernet|WSL|VirtualBox|Docker' -and $_.IPAddress -notmatch '^169\.' -and $_.PrefixOrigin -ne 'WellKnown' } | Select-Object -First 1).IPAddress"`) do set "LAN_IP=%%I"
if "%LAN_IP%"=="" goto noip
echo Adres IP komputera w sieci lokalnej: %LAN_IP%

rem --- 2. Adres API dla aplikacji ---
> ".env.local" echo EXPO_PUBLIC_API_URL=http://%LAN_IP%:8001
echo Zapisano mobile\.env.local: EXPO_PUBLIC_API_URL=http://%LAN_IP%:8001

rem --- 3. Adres zdjec (MinIO) w .env backendu - musi byc osiagalny z telefonu ---
powershell -NoProfile -Command "$f='..\.env'; $new='S3_PUBLIC_URL=http://'+$env:LAN_IP+':9000/media'; if (Test-Path $f) { $lines=@(Get-Content $f) } else { $lines=@() }; $found=$false; $changed=$false; $out=@(); foreach ($l in $lines) { if ($l -match '^S3_PUBLIC_URL=') { $found=$true; if ($l -ne $new) { $changed=$true }; $out+=$new } else { $out+=$l } }; if (-not $found) { $out+=$new; $changed=$true }; if ($changed) { Set-Content -Path $f -Value $out -Encoding ASCII; exit 10 } else { exit 0 }"
if errorlevel 10 goto s3changed
echo S3_PUBLIC_URL w .env bez zmian.
goto deps

:s3changed
echo Zaktualizowano S3_PUBLIC_URL w .env - restartuje API, zeby zdjecia dzialaly na telefonie...
where docker >nul 2>&1
if errorlevel 1 goto nodocker
docker compose -f "..\docker-compose.yml" up -d api
goto deps

:nodocker
echo [UWAGA] Nie znaleziono polecenia docker - uruchom backend przez start.cmd.

:deps
rem --- 4. Zaleznosci ---
if exist node_modules goto run
echo Instaluje zaleznosci - to potrwa chwile...
call npm install
if errorlevel 1 goto npmfail

:run
echo.
echo Uruchamiam Expo. Zeskanuj kod QR aplikacja Expo Go na telefonie.
echo Telefon i komputer musza byc w tej samej sieci Wi-Fi.
echo Jesli Windows zapyta o zapore, zezwol Node.js na sieciach prywatnych.
echo Backend musi dzialac: uruchom ..\start.cmd w osobnym oknie.
echo.
call npx expo start
goto end

:nonode
echo [BLAD] Nie znaleziono Node.js. Zainstaluj Node.js ze strony nodejs.org.
pause
exit /b 1

:noip
echo [BLAD] Nie udalo sie ustalic adresu IP komputera w sieci lokalnej.
echo Polacz sie z Wi-Fi albo wpisz adres recznie w pliku mobile\.env.local, np.:
echo EXPO_PUBLIC_API_URL=http://192.168.1.20:8001
pause
exit /b 1

:npmfail
echo [BLAD] npm install nie powiodl sie.
pause
exit /b 1

:end
endlocal
