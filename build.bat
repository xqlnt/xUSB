@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --onefile --windowed --name DEV-USB --paths src src\gui.py
