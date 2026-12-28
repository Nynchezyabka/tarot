@echo off
REM Installs the libraries the program needs. Run once, after installing Python.
cd /d "%~dp0"
echo.
echo Installing libraries for Tarot presentations...
echo.
py -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Something went wrong. Open README.md, section "Troubleshooting".
    pause
    exit /b 1
)
echo.
echo Done. Now double-click start.bat to open the program.
pause
