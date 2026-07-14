@echo off
REM Сборка Coinly.exe (onefile) из корня проекта Tracker
cd /d "%~dp0"
python -m pip install -q -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm coinly.spec
echo.
echo Готово: dist\Coinly.exe
echo База данных coinly.db создаётся рядом с exe при первом запуске.
pause
