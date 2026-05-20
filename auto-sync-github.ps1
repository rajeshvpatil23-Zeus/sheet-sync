# Auto-commit and push code changes every 30 seconds (if anything changed).
# Excludes cache/, output/, and config.json (local secrets/URLs).

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

if (-not (Test-Path ".git")) {
    Write-Host "Run Setup GitHub.bat first." -ForegroundColor Red
    exit 1
}

$null = git remote get-url origin 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "No git remote. Add origin before using auto-sync." -ForegroundColor Red
    exit 1
}

$Track = @(
    "cohort_mapper.py", "Map cohort.bat", "config.example.json", "README.md",
    ".gitignore", "Setup GitHub.bat", "Push to GitHub.bat", "Auto sync GitHub.bat",
    "auto-sync-github.ps1", "input", ".github"
)

Write-Host "Auto-sync ON (every 30s). Ctrl+C to stop." -ForegroundColor Green
Write-Host "Remote: $(git remote get-url origin)`n"

while ($true) {
    foreach ($item in $Track) {
        if (Test-Path $item) { git add $item 2>$null }
    }
    git add -u 2>$null

    $changes = git status --porcelain
    if ($changes) {
        $msg = "Auto-sync $(Get-Date -Format 'yyyy-MM-dd HH:mm')"
        git commit -m $msg 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "$(Get-Date -Format 'HH:mm:ss') Pushed: $msg" -ForegroundColor Cyan
            git push origin main 2>&1
        }
    }
    Start-Sleep -Seconds 30
}
