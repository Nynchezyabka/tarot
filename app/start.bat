@echo off
REM Starts the program. Uses the card folder from the downloaded repository, so no internet is needed for cards.
cd /d "%~dp0"
if exist "..\tarot_cards_upload" set TAROT_DECK_DIR=..\tarot_cards_upload
py app.py
if errorlevel 1 (
    echo.
    echo The program did not start. Open README.md, section "Troubleshooting".
    pause
)
