@echo off
cd /d "%~dp0\.."

git rev-parse --git-dir >nul 2>&1
if errorlevel 1 (echo Run from project folder after git init. & pause & exit /b 1)

echo === Push to GitHub (sheet-sync) ===
git add src/ scripts/ data/input/ .gitignore README.md config.example.json "Map cohort.bat" .github/ 2>nul
git add -u
git status --short
echo.
set /p MSG=Commit message [Update cohort mapping]: 
if "%MSG%"=="" set MSG=Update cohort mapping
git commit -m "%MSG%"
if not errorlevel 1 git push origin main
if errorlevel 1 echo Push failed. Try: gh auth login
pause
