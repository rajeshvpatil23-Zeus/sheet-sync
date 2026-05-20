@echo off
title NCPD-Connection - Complete GitHub Setup
cd /d "%~dp0"

echo ============================================
echo   NCPD-Connection - GitHub Setup + Push
echo   Account: rajeshvpatil23-Zeus
echo ============================================
echo.

where git >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Install Git: https://git-scm.com/
  pause
  exit /b 1
)

where gh >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Install GitHub CLI: https://cli.github.com/
  echo   Or: winget install GitHub.cli
  pause
  exit /b 1
)

if not exist .git (
  git init
  git branch -M main
)

git remote remove origin 2>nul
git remote add origin https://github.com/rajeshvpatil23-Zeus/NCPD-Connection.git

echo [1/4] Checking GitHub login...
gh auth status >nul 2>&1
if errorlevel 1 (
  echo.
  echo   A browser window will open - sign in as rajeshvpatil23-Zeus
  echo   and approve access. Then return here.
  echo.
  gh auth login -h github.com -p https -w
  if errorlevel 1 (
    echo [ERROR] Login failed.
    pause
    exit /b 1
  )
)

echo [2/4] Staging project files...
git add cohort_mapper.py "Map cohort.bat" config.example.json README.md .gitignore input/ "Setup GitHub.bat" "Push to GitHub.bat" "Auto sync GitHub.bat" "Do Everything.bat" auto-sync-github.ps1 .github/ 2>nul
git add -u 2>nul

echo [3/4] Committing...
git status --short
for /f "tokens=*" %%a in ('git status --porcelain') do (
  set HAS_CHANGES=1
)
git commit -m "NCPD-Connection: cohort mapping automation" 2>nul
if errorlevel 1 (
  echo   No new changes or already committed.
)

echo [4/4] Creating repo and pushing...
gh repo view rajeshvpatil23-Zeus/NCPD-Connection >nul 2>&1
if errorlevel 1 (
  gh repo create NCPD-Connection --public --description "NCPD - Connection: cohort mapping to New Courses Process Doc" --source=. --remote=origin --push
) else (
  git push -u origin main
)

if errorlevel 1 (
  echo.
  echo [ERROR] Push failed. Try running this file again after login.
  pause
  exit /b 1
)

echo.
echo ============================================
echo   DONE!
echo   https://github.com/rajeshvpatil23-Zeus/NCPD-Connection
echo ============================================
echo.
echo   Map cohort     - run mapping
echo   Push to GitHub - push future changes
echo.
pause
