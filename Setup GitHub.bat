@echo off
cd /d "%~dp0"
echo === Cohort Mapping - GitHub setup ===
echo.

where git >nul 2>&1
if errorlevel 1 (
  echo Git is not installed. Install from https://git-scm.com/
  pause
  exit /b 1
)

if not exist .git (
  git init
  git branch -M main
)

git add .
git status
echo.
set /p MSG=First commit message [Initial commit]: 
if "%MSG%"=="" set MSG=Initial commit
git commit -m "%MSG%" 2>nul
if errorlevel 1 (
  echo Nothing new to commit, or commit failed.
)

echo.
echo Next steps:
echo   1. Create empty repo on https://github.com/new
echo   2. Run these commands ^(replace YOUR_USER and REPO^):
echo.
echo      git remote add origin https://github.com/rajeshvpatil23-Zeus/NCPD-Connection.git
echo      git push -u origin main
echo.
echo   Or if GitHub CLI is logged in:
echo      gh repo create NCPD-Connection --public --source=. --remote=origin --push
echo.
pause
