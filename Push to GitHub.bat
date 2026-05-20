@echo off
cd /d "%~dp0"

git rev-parse --git-dir >nul 2>&1
if errorlevel 1 (
  echo Not a git repo. Run Setup GitHub.bat first.
  pause
  exit /b 1
)

git remote get-url origin >nul 2>&1
if errorlevel 1 (
  echo No remote 'origin' configured.
  echo Run: git remote add origin https://github.com/YOUR_USER/YOUR_REPO.git
  pause
  exit /b 1
)

echo === Pushing to GitHub ===
git add cohort_mapper.py "Map cohort.bat" config.example.json README.md .gitignore input/ "Setup GitHub.bat" "Push to GitHub.bat" "Auto sync GitHub.bat" auto-sync-github.ps1 .github/ 2>nul
git add -u

git status --short
echo.
set /p MSG=Commit message [Update cohort mapping]: 
if "%MSG%"=="" set MSG=Update cohort mapping

git commit -m "%MSG%"
if errorlevel 1 (
  echo No changes to commit.
) else (
  git push origin main
  if errorlevel 1 (
    echo Push failed. Try: gh auth login
  ) else (
    echo Done. GitHub is up to date.
  )
)
pause
