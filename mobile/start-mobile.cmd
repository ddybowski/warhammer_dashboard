@echo off
setlocal
cd /d "%~dp0"
title Warhammer Painting Hub - mobile

echo === Warhammer Painting Hub - aplikacja mobilna ===
echo.

where node >nul 2>&1
if errorlevel 1 goto nonode

rem --- 1. Adres IP komputera w sieci lokalnej ---
rem Mozna podac recznie: start-mobile.cmd 192.168.1.20
set "LAN_IP=%~1"
if not "%LAN_IP%"=="" goto haveip
rem Fizyczna karta (Ethernet / Wi-Fi), z pominieciem VPN i kart wirtualnych; najpierw kabel.
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "$ads = Get-NetAdapter -Physical | Where-Object { $_.Status -eq 'Up' -and ($_.Name + ' ' + $_.InterfaceDescription) -notmatch 'VPN|TAP|TUN|WireGuard|Pritunl|OpenVPN|Tailscale|ZeroTier|Virtual|Hyper-V|VirtualBox|VMware' } | Sort-Object { if ($_.MediaType -eq '802.3') { 0 } else { 1 } }; foreach ($a in $ads) { $ip = Get-NetIPAddress -AddressFamily IPv4 -InterfaceIndex $a.ifIndex -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -notmatch '^169\.' } | Select-Object -First 1 -ExpandProperty IPAddress; if ($ip) { $ip; break } }"`) do set "LAN_IP=%%I"
if "%LAN_IP%"=="" goto noip
:haveip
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
rem Expo ma pokazac w kodzie QR ten sam adres (inaczej moze wybrac VPN)
set "REACT_NATIVE_PACKAGER_HOSTNAME=%LAN_IP%"
call npx expo start
goto end

:nonode
echo [BLAD] Nie znaleziono Node.js. Zainstaluj Node.js ze strony nodejs.org.
pause
exit /b 1

:noip
echo [BLAD] Nie udalo sie ustalic adresu IP komputera w sieci lokalnej.
echo Podaj adres recznie, np.: start-mobile.cmd 192.168.1.20
echo (adres sprawdzisz poleceniem: ipconfig, karta Ethernet lub Wi-Fi)
pause
exit /b 1

:npmfail
echo [BLAD] npm install nie powiodl sie.
pause
exit /b 1

:end
endlocal
