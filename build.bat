@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --onefile --windowed --name DEV-USB --paths src --add-data "src;src" src\gui.py
