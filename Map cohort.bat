@echo off
cd /d "%~dp0"
python src\cohort_mapper.py
if errorlevel 1 pause
