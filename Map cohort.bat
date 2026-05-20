@echo off
cd /d "%~dp0"
python cohort_mapper.py
if errorlevel 1 pause
