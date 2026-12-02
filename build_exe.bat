@echo off
echo Building slim standalone GTA 6 100.exe...
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "GTA 6 100" --icon "gta6_100.ico" --add-data "gta6_database.json;." --add-data "gta6_100.ico;." --add-data "leonida_map.png;." --collect-data customtkinter --exclude-module numpy --exclude-module psutil --exclude-module scipy --exclude-module matplotlib --exclude-module pandas --exclude-module pytest --exclude-module unittest app.py
if %ERRORLEVEL% NEQ 0 (
    echo Build failed!
    pause
    exit /b 1
)
echo.
echo Build complete: dist\GTA 6 100.exe
pause
