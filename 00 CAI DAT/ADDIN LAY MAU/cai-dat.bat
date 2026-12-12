@echo off
setlocal
chcp 65001 >nul
set "ZIP="
for %%F in ("%~dp0DSCons.LayMau-*.zip") do set "ZIP=%%~fF"
if not defined ZIP (
  echo Khong thay tep DSCons.LayMau-*.zip canh tep nay. Giai nen ca thu muc truoc khi chay.
  pause
  exit /b 1
)
set "TAM=%TEMP%\DSCons.LayMau.cai-dat"
if exist "%TAM%" rmdir /s /q "%TAM%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -LiteralPath $env:ZIP -DestinationPath $env:TAM -Force"
if errorlevel 1 (
  echo Khong giai nen duoc tep zip.
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%TAM%\cai-dat.ps1"
echo.
pause
