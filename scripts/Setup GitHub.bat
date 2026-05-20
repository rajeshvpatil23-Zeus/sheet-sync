@echo off
cd /d "%~dp0\.."
echo Remote: https://github.com/rajeshvpatil23-Zeus/sheet-sync.git
git remote remove origin 2>nul
git remote add origin https://github.com/rajeshvpatil23-Zeus/sheet-sync.git
git remote -v
pause
