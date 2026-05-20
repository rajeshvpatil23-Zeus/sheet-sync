# Cohort Mapping Automation

Maps cohort rows to the New Courses Process Doc and exports batch dates, prefixes, and LMS fields.

## Quick start

1. Copy `config.example.json` to `config.json` and add your Google Sheet URLs + tab names.
2. Share sheets: **Anyone with the link → Viewer**.
3. Double-click **`Map cohort.bat`** (or run `python cohort_mapper.py`).

Output: `output/cohort_mapping_YYYY-MM-DD_HHMMSS.csv`

## Folder layout

```
input/cohort/     — optional local cohort CSVs
input/process/    — optional local process CSVs
cache/            — latest sheet downloads (auto)
output/           — dated mapping results (auto)
```

## Push to GitHub

**One-time setup**

1. Install [Git](https://git-scm.com/) and sign in to GitHub.
2. Repo: [github.com/rajeshvpatil23-Zeus/NCPD-Connection](https://github.com/rajeshvpatil23-Zeus/NCPD-Connection)
3. In this folder, run **`Setup GitHub.bat`** once (or follow commands below).
4. Log in: `gh auth login` (if you use GitHub CLI).

**After you change code**

- Run **`Push to GitHub.bat`** — commits and pushes your changes.

**Auto-push on save (optional)**

- Run **`Auto sync GitHub.bat`** — watches this folder and pushes when you save `.py`, `.json`, `.bat`, or `.md` files. Leave the window open while you work.

## Commands

| Action | Command |
|--------|---------|
| Map cohorts | `Map cohort` or `Map cohort.bat` |
| Push changes | `Push to GitHub.bat` |
| Auto push | `Auto sync GitHub.bat` |
