@echo off
rem Nhap dup de mo app (dung Python di kem Siril)
cd /d "%~dp0"
start "" "%LOCALAPPDATA%\siril\venv\Scripts\pythonw.exe" -s -m astrostudio gui %*
