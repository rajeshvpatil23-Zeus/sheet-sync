# Sheet Sync — Cohort Mapping

Maps **Cohort Data** to **New course Process Doc** and exports batch timelines.

**Repo:** [github.com/rajeshvpatil23-Zeus/sheet-sync](https://github.com/rajeshvpatil23-Zeus/sheet-sync)

## Project layout

```
sheet-sync/
├── Map cohort.bat          ← RUN THIS (main command)
├── Do Everything.bat       ← shortcuts to scripts/
├── Push to GitHub.bat
├── config.json             ← your sheet URLs (not on GitHub)
├── config.example.json
├── README.md
│
├── src/
│   └── cohort_mapper.py    ← mapping logic
│
├── scripts/                ← Git & utility scripts
│   ├── Do Everything.bat
│   ├── Push to GitHub.bat
│   └── Auto sync GitHub.bat
│
└── data/
    ├── input/cohort/       ← optional local CSV uploads
    ├── input/process/
    ├── cache/              ← latest Google Sheet downloads
    ├── output/             ← dated mapping results
    └── archive/            ← old CSV backups
```

## Quick start

1. Copy `config.example.json` → `config.json` (if needed).
2. Share Google Sheets: **Anyone with the link → Viewer**.
3. Double-click **`Map cohort.bat`**.

Output: `data/output/cohort_mapping_YYYY-MM-DD_HHMMSS.csv`

## Commands

| Action | Run |
|--------|-----|
| **Map cohorts** | `Map cohort.bat` |
| Push code to GitHub | `Push to GitHub.bat` |
| Open repo | `scripts/Create Repo in Browser.bat` |

## Google Sheets (config.json)

| Tab | Purpose |
|-----|---------|
| Cohort Data | Cohort list (id, name, test_week, track_name, institute) |
| New course Process Doc | Batch names, foundation & batch start dates |
