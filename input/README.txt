COHORT MAPPING — INPUT FOLDER
=============================

Put your CSV files here:

  input/cohort/   → Cohort rows (id, name, test_week, track_name, institute, …)
  input/process/  → Optional local copy of process doc (if not using Google Sheet)

When you run "Map cohort":
  • If config says source = "ask" → you pick a file from the list
  • If config has Google Sheet URL → latest data is pulled automatically (saved in cache/)

Copy config.example.json to config.json and add your sheet links + tab names.
