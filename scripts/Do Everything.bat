@echo off
cd /d "%~dp0\.."
title sheet-sync - Push to GitHub

echo ============================================
echo   Push to https://github.com/rajeshvpatil23-Zeus/sheet-sync
echo ============================================
echo.

where git >nul 2>&1
if errorlevel 1 (echo Install Git from https://git-scm.com/ & pause & exit /b 1)

if not exist .git (git init & git branch -M main)
git remote remove origin 2>nul
git remote add origin https://github.com/rajeshvpatil23-Zeus/sheet-sync.git

where gh >nul 2>&1
if not errorlevel 1 (
  gh auth status >nul 2>&1
  if errorlevel 1 gh auth login -h github.com -p https -w
)

git add src/ scripts/ data/input/ .gitignore README.md config.example.json "Map cohort.bat" .github/ 2>nul
git add -u
git commit -m "Update cohort mapping" 2>nul
git push -u origin main
if errorlevel 1 (echo Push failed. Run: gh auth login & pause & exit /b 1)

echo.
echo SUCCESS: https://github.com/rajeshvpatil23-Zeus/sheet-sync
pause
