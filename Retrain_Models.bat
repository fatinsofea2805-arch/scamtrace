@echo off
cd /d "%~dp0"
python src\prepare_data.py
python src\train.py
pause
