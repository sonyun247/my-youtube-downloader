@echo off
:: Change directory to where this batch file is located
cd /d "%~dp0"

:: Run the GUI program using pythonw.exe (which hides the console window)
start "" ".\.venv\Scripts\pythonw.exe" "main.py"
