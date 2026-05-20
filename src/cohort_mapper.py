"""
Cohort mapping: match weekly cohort rows to New Courses Process Doc.

MATCH INPUT (only these fields are used to find a process row):
  id, name, test_week, track_name, institute

OUTPUT columns are filled from the matched process row + cohort row lookup by id
(lms_batch_id, lms_section_ids, enable_kit — not used for matching).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT / "config.json"
DATA_DIR = ROOT / "data"

# Folders (overridden from config.json)
INPUT_DIR = DATA_DIR / "input"
INPUT_COHORT_DIR = INPUT_DIR / "cohort"
INPUT_PROCESS_DIR = INPUT_DIR / "process"
OUTPUT_DIR = DATA_DIR / "output"
CACHE_DIR = DATA_DIR / "cache"
ARCHIVE_DIR = DATA_DIR / "archive"

# Legacy CSV backups
DEFAULT_COHORT = ARCHIVE_DIR / "Cohort Mapping Weekly - Cohort Data.csv"
DEFAULT_PROCESS = ARCHIVE_DIR / "New Courses Process Doc - key_timelines.csv"

COHORT_FILE = DEFAULT_COHORT
PROCESS_FILE = DEFAULT_PROCESS
OUTPUT_FILE = OUTPUT_DIR / "cohort_mapping.csv"

INPUT_FIELDS = ("id", "name", "test_week", "track_name", "institute")
OUTPUT_FIELDS = (
    "cohort_id",
    "batch_id",
    "hall_ticket_prefix",
    "student_prefix",
    "foundation_starts",
    "batch_start_date",
    "lms_batch_id",
    "lms_section_ids",
    "manager_id",
    "enable_kit",
    "disable_welcome_kit_tshirt",
)

# Fuzzy program-name match must reach this score to fill output
MIN_PROGRAM_SCORE = 0.52
# Scores at or above this are reported as "exact" (high-confidence)
EXACT_PROGRAM_SCORE = 0.95
EXACT_INSTITUTE_SCORE = 0.88


def norm_text(s: str) -> str:
    s = (s or "").strip().lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def norm_test_week(tw: str) -> str:
    tw = (tw or "").strip().upper()
    m = re.search(r"T?\s*(\d+)", tw)
    return m.group(1) if m else tw.replace("T", "").strip()


def resolve_test_week(row: dict[str, str]) -> str:
    for field in ("test_week", "weekx"):
        n = norm_test_week(row.get(field, ""))
        if n:
            return n
    m = re.search(r"-T(\d+)\b", row.get("name", ""), re.I)
    return m.group(1) if m else ""


def text_similarity(a: str, b: str) -> float:
    a, b = norm_text(a), norm_text(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    if a in b or b in a:
        return 0.92
    return SequenceMatcher(None, a, b).ratio()


INSTITUTE_KEYS = (
    "bitsom",
    "iim ranchi",
    "iim trichy",
    "iim sirmaur",
    "iim mumbai",
    "iim rohtak",
    "iit patna",
    "iit mandi",
    "iit roorkee",
    "iit hyderabad",
    "iit delhi",
    "iit guwahati",
    "iit ropar",
    "tihan",
    "iitr",
    "iitg",
    "imt ghaziabad",
    "mit idss",
    "sp jain",
    "nmims",
    "axis bank",
    "pwc",
    "rotman",
)


def institute_keys(s: str) -> set[str]:
    n = norm_text(s)
    keys = {k for k in INSTITUTE_KEYS if k in n}
    if "bitsom" in n or "bits school" in n or re.search(r"\bbits\b", n):
        keys.add("bits_group")
    if "ihub" in n or "divyasampark" in n or "iit roorkee" in n:
        keys.add("iit roorkee")
    if "e&ict" in n or "eiect" in n.replace(" ", ""):
        keys.add("iit roorkee")
    if "cce" in n and "mandi" in n:
        keys.add("iit mandi")
    if "vishlesan" in n or "tih" in n.split():
        keys.add("iit patna")
    if "fitt" in n:
        keys.add("iit delhi")
    return keys


def institute_similarity(cohort_inst: str, process_inst: str) -> float:
    a, b = norm_text(cohort_inst), norm_text(process_inst)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    if a in b or b in a:
        return 0.9
    ka, kb = institute_keys(cohort_inst), institute_keys(process_inst)
    if ka and kb and (ka & kb):
        return 0.88
    ta, tb = set(a.split()), set(b.split())
    if ta and tb:
        overlap = len(ta & tb) / max(len(ta), len(tb))
        if overlap >= 0.6:
            return 0.75 + overlap * 0.2
    return SequenceMatcher(None, a, b).ratio()


@dataclass
class ProcessRow:
    institute: str
    program_name: str
    test_week_norm: str
    batch_name: str
    batch_start: str
    foundation_start: str
    student_prefix: str
    foundation_sections: str
    kit: str


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        return {}
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return json.load(f)


def apply_folder_config(cfg: dict) -> None:
    global INPUT_DIR, INPUT_COHORT_DIR, INPUT_PROCESS_DIR, OUTPUT_DIR, CACHE_DIR, DATA_DIR, ARCHIVE_DIR
    folders = cfg.get("folders", {})
    data_root = ROOT / folders.get("data", "data")
    DATA_DIR = data_root
    INPUT_DIR = data_root / folders.get("input", "input")
    INPUT_COHORT_DIR = INPUT_DIR / "cohort"
    INPUT_PROCESS_DIR = INPUT_DIR / "process"
    OUTPUT_DIR = data_root / folders.get("output", "output")
    CACHE_DIR = data_root / folders.get("cache", "cache")
    ARCHIVE_DIR = data_root / "archive"
    for d in (INPUT_COHORT_DIR, INPUT_PROCESS_DIR, OUTPUT_DIR, CACHE_DIR, ARCHIVE_DIR):
        d.mkdir(parents=True, exist_ok=True)


def parse_spreadsheet_id(url: str) -> str:
    m = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", (url or "").strip())
    if not m:
        raise ValueError(f"Not a Google Sheets URL: {url}")
    return m.group(1)


def gid_from_url(url: str) -> str:
    m = re.search(r"[#?&]gid=(\d+)", url or "")
    return m.group(1) if m else ""


def discover_tab_gids(sheet_id: str) -> dict[str, str]:
    """Best-effort: read tab titles → gid from a public sheet's edit page."""
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/edit"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    tabs: dict[str, str] = {}
    for m in re.finditer(
        r'\{"sheetId":(\d+).*?"title":"((?:\\.|[^"\\])*)"',
        html,
        re.DOTALL,
    ):
        gid, title = m.group(1), m.group(2)
        title = title.encode().decode("unicode_escape") if "\\u" in title else title
        tabs[title.strip()] = gid
    return tabs


def resolve_sheet_gid(sheet_cfg: dict) -> str:
    url = (sheet_cfg.get("url") or "").strip()
    tab_gid = (sheet_cfg.get("tab_gid") or "").strip()
    tab_name = (sheet_cfg.get("tab_name") or "").strip()
    if tab_gid:
        return tab_gid
    gid_in_url = gid_from_url(url)
    if gid_in_url:
        return gid_in_url
    if not tab_name:
        raise ValueError("Set tab_name or tab_gid in config.json google_sheet section")
    sheet_id = parse_spreadsheet_id(url)
    tabs = discover_tab_gids(sheet_id)
    if tab_name in tabs:
        return tabs[tab_name]
    # case-insensitive fallback
    lower = {k.lower(): v for k, v in tabs.items()}
    if tab_name.lower() in lower:
        return lower[tab_name.lower()]
    known = ", ".join(sorted(tabs.keys())[:12])
    raise ValueError(
        f"Tab '{tab_name}' not found. Available tabs include: {known}"
        + (" ..." if len(tabs) > 12 else "")
    )


def fetch_google_sheet_tab(sheet_cfg: dict, dest: Path, label: str) -> None:
    url = (sheet_cfg.get("url") or "").strip()
    if not url or "PASTE_" in url:
        raise ValueError(f"Add a real Google Sheet URL for {label} in config.json")
    sheet_id = parse_spreadsheet_id(url)
    gid = resolve_sheet_gid(sheet_cfg)
    export_url = (
        f"https://docs.google.com/spreadsheets/d/{sheet_id}/export"
        f"?format=csv&gid={gid}"
    )
    tab_name = sheet_cfg.get("tab_name") or gid
    print(f"  Downloading {label} (tab: {tab_name}, gid: {gid})...")
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(export_url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = resp.read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise RuntimeError(
                f"Could not download {label} (HTTP {e.code} - access denied).\n"
                "  In Google Sheets: Share -> General access -> 'Anyone with the link' -> Viewer.\n"
                "  Then run Map cohort again. (Signed-in-only sheets cannot be pulled automatically.)"
            ) from e
        raise RuntimeError(
            f"Could not download {label} (HTTP {e.code}). Check URL and tab name/gid."
        ) from e
    if b"<html" in data[:500].lower():
        raise RuntimeError(
            f"Download for {label} returned HTML. Check URL, tab name, and sharing."
        )
    dest.write_bytes(data)
    print(f"  Saved -> {dest.relative_to(ROOT)}")


def list_csv_files(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(folder.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)


def pick_csv_file(folder: Path, label: str, cli_choice: str | None) -> Path:
    files = list_csv_files(folder)
    if not files:
        raise FileNotFoundError(
            f"No CSV files in {folder.relative_to(ROOT)}/\n"
            f"  Add your {label} .csv there, or use google_sheet in config.json"
        )
    if cli_choice:
        if cli_choice.isdigit():
            return files[int(cli_choice) - 1]
        match = [f for f in files if cli_choice.lower() in f.name.lower()]
        if len(match) == 1:
            return match[0]
        raise ValueError(f"Could not find file matching: {cli_choice}")

    if len(files) == 1:
        print(f"  Using only {label} file: {files[0].name}")
        return files[0]

    print(f"\nSelect {label} file from {folder.relative_to(ROOT)}/:")
    for i, f in enumerate(files, 1):
        modified = datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        print(f"  {i}. {f.name}  (modified {modified})")
    while True:
        choice = input("Enter number [1]: ").strip() or "1"
        if choice.isdigit() and 1 <= int(choice) <= len(files):
            return files[int(choice) - 1]
        print("  Invalid choice, try again.")


def resolve_data_path(
    block: dict,
    label: str,
    input_folder: Path,
    cache_filename: str,
    fallback: Path,
    cli_file: str | None,
    select_on_run: bool,
) -> tuple[Path, str]:
    source = (block.get("source") or "ask").strip().lower()
    local_file = (block.get("local_file") or "").strip()
    sheet_cfg = block.get("google_sheet") or {}

    if source == "google_sheet":
        dest = CACHE_DIR / cache_filename
        try:
            fetch_google_sheet_tab(sheet_cfg, dest, label)
            return dest, "google_sheet (live)"
        except RuntimeError as e:
            if dest.exists():
                print(f"  WARNING: Sheet download failed; using cached {dest.name}")
                return dest, "cache (previous download)"
            if fallback.exists():
                print(f"  WARNING: {e}")
                print(f"  Falling back to: {fallback.name}")
                return fallback, "local fallback (share sheet to enable live pull)"
            raise

    if local_file:
        path = ROOT / local_file
        if path.exists():
            return path, f"local ({local_file})"
        print(f"  WARNING: local_file not found: {path}")

    if source in ("ask", "local", ""):
        files = list_csv_files(input_folder)
        if not files and fallback.exists():
            return fallback, "data/archive (backup CSV)"
        if select_on_run or source == "ask":
            path = pick_csv_file(input_folder, label, cli_file)
            return path, "input folder (selected)"
        if files:
            return files[0], "input folder (latest)"
        raise FileNotFoundError(f"No {label} data found")

    if fallback.exists():
        return fallback, "data/archive (backup CSV)"
    raise FileNotFoundError(f"Unknown source '{source}' for {label}")


def make_output_path(cfg: dict) -> Path:
    out_cfg = cfg.get("output", {})
    prefix = (out_cfg.get("prefix") or "cohort_mapping").strip()
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    return OUTPUT_DIR / f"{prefix}_{stamp}.csv"


def prepare_data_files(args: argparse.Namespace) -> None:
    global COHORT_FILE, PROCESS_FILE, OUTPUT_FILE, DEFAULT_COHORT, DEFAULT_PROCESS
    cfg = load_config()
    apply_folder_config(cfg if cfg else {"folders": {}})
    DEFAULT_COHORT = ARCHIVE_DIR / "Cohort Mapping Weekly - Cohort Data.csv"
    DEFAULT_PROCESS = ARCHIVE_DIR / "New Courses Process Doc - key_timelines.csv"

    select_on_run = cfg.get("select_file_on_run", True) if cfg else True
    if args.cohort_file:
        select_on_run = False

    print("Cohort Mapping - data sources")
    print(f"  data/input/cohort/  -> {INPUT_COHORT_DIR}")
    print(f"  data/input/process/ -> {INPUT_PROCESS_DIR}")
    print(f"  data/output/        -> {OUTPUT_DIR}")
    print(f"  data/cache/         -> {CACHE_DIR}")
    print()

    if not cfg:
        print("No config.json - using defaults.")
        print("  Copy config.example.json to config.json to add Google Sheet links.\n")
        cohort_block = {"source": "ask"}
        process_block = {"source": "ask"}
    else:
        print(f"Config: {CONFIG_FILE.name}\n")
        cohort_block = cfg.get("cohort", {})
        process_block = cfg.get("process_doc", {})

    try:
        COHORT_FILE, c_src = resolve_data_path(
            cohort_block,
            "cohort",
            INPUT_COHORT_DIR,
            "cohort_latest.csv",
            DEFAULT_COHORT,
            args.cohort_file,
            select_on_run,
        )
        PROCESS_FILE, p_src = resolve_data_path(
            process_block,
            "process doc",
            INPUT_PROCESS_DIR,
            "process_latest.csv",
            DEFAULT_PROCESS,
            args.process_file,
            select_on_run and not args.process_file,
        )
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        print(f"\nERROR: {e}")
        sys.exit(1)

    OUTPUT_FILE = make_output_path(cfg)
    print(f"\n  Cohort:  {COHORT_FILE.name}  <- {c_src}")
    print(f"  Process: {PROCESS_FILE.name}  <- {p_src}")
    print(f"  Output:  {OUTPUT_FILE.relative_to(ROOT)}")


def load_process_doc() -> list[ProcessRow]:
    with open(PROCESS_FILE, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    hdr = rows[0]
    col = {c.strip(): i for i, c in enumerate(hdr)}

    def idx(part: str) -> int:
        for c, i in col.items():
            if part.lower() in c.lower():
                return i
        raise KeyError(part)

    ix = {
        "inst": idx("Institute"),
        "prog": idx("Program Name"),
        "tw": idx("Test week"),
        "pre": idx("Pre-req"),
        "bs": idx("Batch Start"),
        "bn": idx("Batch Name"),
        "prefix": idx("Student Code Prefixes"),
        "fdn_sec": idx("Foundation Sections"),
        "kit": idx("Kit"),
    }

    out: list[ProcessRow] = []
    for r in rows[1:]:
        if len(r) <= ix["bn"]:
            continue

        def g(key: str) -> str:
            i = ix[key]
            return r[i].strip() if len(r) > i else ""

        tw = g("tw")
        out.append(
            ProcessRow(
                institute=g("inst"),
                program_name=g("prog"),
                test_week_norm=norm_test_week(tw),
                batch_name=g("bn"),
                batch_start=g("bs"),
                foundation_start=g("pre"),
                student_prefix=g("prefix"),
                foundation_sections=g("fdn_sec"),
                kit=g("kit"),
            )
        )
    return out


def load_cohort_inputs() -> list[dict[str, str]]:
    """Match keys from INPUT_FIELDS only; resolve test week from row when blank."""
    with open(COHORT_FILE, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        cohorts = []
        for row in reader:
            c = {k: (row.get(k) or "").strip() for k in INPUT_FIELDS}
            c["_resolved_test_week"] = resolve_test_week(row)
            c["_full_row"] = row
            cohorts.append(c)
        return cohorts


def classify_match(prog_score: float, inst_score: float) -> str:
    if prog_score >= EXACT_PROGRAM_SCORE and inst_score >= EXACT_INSTITUTE_SCORE:
        return "exact"
    return "fuzzy"


def find_best_match(
    cohort: dict[str, str], process_rows: list[ProcessRow]
) -> tuple[ProcessRow | None, str, float]:
    tw = cohort.get("_resolved_test_week") or norm_test_week(cohort["test_week"])
    if not tw:
        return None, "unmatched", 0.0

    candidates = [p for p in process_rows if p.test_week_norm == tw]
    if not candidates:
        return None, "unmatched", 0.0

    inst = cohort["institute"]
    track = cohort["track_name"]
    scored: list[tuple[ProcessRow, float, float, float]] = []

    for p in candidates:
        inst_score = institute_similarity(inst, p.institute)
        if inst_score < 0.45:
            continue
        prog_score = text_similarity(track, p.program_name)
        combined = prog_score * 0.65 + inst_score * 0.35
        scored.append((p, combined, prog_score, inst_score))

    if not scored:
        return None, "unmatched", 0.0

    scored.sort(key=lambda x: x[1], reverse=True)
    best, best_combined, best_prog, best_inst = scored[0]

    if best_prog < MIN_PROGRAM_SCORE and best_combined < MIN_PROGRAM_SCORE:
        return None, "unmatched", best_combined

    match_kind = classify_match(best_prog, best_inst)

    if len(scored) > 1:
        s2 = scored[1]
        if s2[1] >= best_combined - 0.03 and s2[2] >= best_prog - 0.05:
            return best, "ambiguous", best_combined

    return best, match_kind, best_combined


def hall_ticket_prefix(process: ProcessRow) -> str:
    v = (process.foundation_sections or "").strip()
    if not v or v.lower() in ("no match", "na", "-"):
        return ""
    return v


def lms_section_ids(full_row: dict[str, str]) -> str:
    ids = []
    for i in range(1, 6):
        v = (full_row.get(f"sectionId{i}") or "").strip()
        if v:
            ids.append(v)
    return ",".join(ids)


def enable_kit_value(full_row: dict[str, str], process: ProcessRow | None) -> str:
    show = (full_row.get("showKit") or "").strip().upper()
    if show in ("TRUE", "FALSE"):
        return show
    if process and process.kit:
        return process.kit.upper()
    return ""


def build_output_row(
    cohort: dict[str, str],
    match: ProcessRow | None,
    match_kind: str,
) -> dict[str, str]:
    full = cohort["_full_row"]
    empty = {f: "" for f in OUTPUT_FIELDS}
    empty["cohort_id"] = cohort["id"]
    empty["manager_id"] = ""
    empty["disable_welcome_kit_tshirt"] = ""

    if not match or match_kind == "unmatched":
        empty["lms_batch_id"] = (full.get("lmsBatchId") or "").strip()
        empty["lms_section_ids"] = lms_section_ids(full)
        empty["enable_kit"] = enable_kit_value(full, None)
        return empty

    empty.update(
        {
            "batch_id": match.batch_name,
            "hall_ticket_prefix": hall_ticket_prefix(match),
            "student_prefix": match.student_prefix,
            "foundation_starts": match.foundation_start,
            "batch_start_date": match.batch_start,
            "lms_batch_id": (full.get("lmsBatchId") or "").strip(),
            "lms_section_ids": lms_section_ids(full),
            "enable_kit": enable_kit_value(full, match),
        }
    )
    return empty


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Map cohorts to process doc timelines")
    p.add_argument(
        "--cohort-file",
        help="CSV filename in input/cohort/ (skips interactive pick)",
    )
    p.add_argument(
        "--process-file",
        help="CSV filename in input/process/ (skips interactive pick)",
    )
    return p.parse_args()


def run() -> int:
    args = parse_args()
    prepare_data_files(args)
    print()

    if not COHORT_FILE.exists():
        print(f"ERROR: Missing cohort file:\n  {COHORT_FILE}")
        return 1
    if not PROCESS_FILE.exists():
        print(f"ERROR: Missing process doc:\n  {PROCESS_FILE}")
        return 1

    process_rows = load_process_doc()
    cohorts = load_cohort_inputs()

    stats = {"exact": 0, "fuzzy": 0, "ambiguous": 0, "unmatched": 0}
    rows_out: list[dict[str, str]] = []

    for c in cohorts:
        match, kind, _score = find_best_match(c, process_rows)
        stats[kind] = stats.get(kind, 0) + 1
        rows_out.append(build_output_row(c, match, kind))

    with open(OUTPUT_FILE, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=OUTPUT_FIELDS)
        w.writeheader()
        w.writerows(rows_out)

    filled = sum(1 for r in rows_out if r["batch_id"])
    print(f"\nDone. Output saved:\n  {OUTPUT_FILE}")
    print(f"Rows: {len(rows_out)} | With batch_id: {filled}")
    print()
    print("Match method (NOT all rows are 100% exact string matches):")
    print(f"  exact     - high confidence: {stats.get('exact', 0)}")
    print(f"  fuzzy     - program name similarity: {stats.get('fuzzy', 0)}")
    print(f"  ambiguous - close tie (review): {stats.get('ambiguous', 0)}")
    print(f"  unmatched - left blank: {stats.get('unmatched', 0)}")
    return 0


if __name__ == "__main__":
    sys.exit(run())
