@echo off
cd /d "%~dp0"
echo Installing requirements...
python -m pip install -r requirements.txt
echo.
echo Starting UniEvents... open http://127.0.0.1:5000 in your browser
start "" http://127.0.0.1:5000
python app.py
pause
