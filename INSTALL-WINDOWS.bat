@echo off
setlocal
title S7R-d [PHONE-PC] Installer
cd /d "%~dp0"

:: --- Admin permission (Bluetooth service, COM port, Hypervisor ke liye) ---
net session >nul 2>&1
if %errorlevel% neq 0 (
  echo Admin permission mang raha hoon... "Yes" dabayein.
  powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)

:: --- Execution policy fix: internet se aayi files unblock + is user ke liye scripts allow ---
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-ChildItem -LiteralPath '%~dp0.' -Recurse -File | Unblock-File -ErrorAction SilentlyContinue; try { Set-ExecutionPolicy -Scope CurrentUser RemoteSigned -Force -ErrorAction Stop } catch { }"

:: --- Installer (Bypass ke saath, policy jo bhi ho) ---
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\install.ps1"
echo.
pause
