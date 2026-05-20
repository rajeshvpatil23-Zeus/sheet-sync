@echo off
title sheet-sync - Push to GitHub
cd /d "%~dp0"

echo ============================================
echo   sheet-sync - Push cohort mapping code
echo   https://github.com/rajeshvpatil23-Zeus/sheet-sync
echo ============================================
echo.

where git >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Install Git from https://git-scm.com/
  pause
  exit /b 1
)

if not exist .git git init
git branch -M main 2>nul
git remote remove origin 2>nul
git remote add origin https://github.com/rajeshvpatil23-Zeus/sheet-sync.git

where gh >nul 2>&1
if not errorlevel 1 (
  gh auth status >nul 2>&1
  if errorlevel 1 (
    echo Sign in as rajeshvpatil23-Zeus in the browser...
    gh auth login -h github.com -p https -w
  )
)

echo Staging files...
git add cohort_mapper.py "Map cohort.bat" config.example.json README.md .gitignore input/ cache/.gitkeep output/.gitkeep "Setup GitHub.bat" "Push to GitHub.bat" "Auto sync GitHub.bat" "Do Everything.bat" auto-sync-github.ps1 .github/ 2>nul
git add -u 2>nul

git commit -m "Cohort mapping: Google Sheets sync, Map cohort, input/output folders" 2>nul

echo Pushing to sheet-sync...
git push -u origin main
if errorlevel 1 (
  echo.
  echo Push failed - sign in required:
  echo   1. Run: gh auth login
  echo   2. Or use GitHub Desktop / VS Code Source Control
  echo   3. Repo: https://github.com/rajeshvpatil23-Zeus/sheet-sync
  pause
  exit /b 1
)

echo.
echo SUCCESS: https://github.com/rajeshvpatil23-Zeus/sheet-sync
pause
