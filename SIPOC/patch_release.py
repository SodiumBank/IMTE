
"""
patch_release.py — bump SemVer, run file audit, and update CHANGELOG + CHATGPT_LOG
with an auto-generated highlight list from Master_Index.xlsx Changes_Log.

Usage:
  python patch_release.py [--bump patch|minor|major] [--note "quick note"] [--top 12]

Behavior:
  - Reads VERSION.txt (creates 0.5.0 if missing), bumps SemVer.
  - Runs file_audit.py to capture a new snapshot.
  - Reads the latest Snapshot_ID from Master_Index.xlsx → Snapshots and gathers rows
    from Changes_Log for that snapshot.
  - Updates CHANGELOG.md: inserts a new version section with date, note, and
    **Added / Changed / Removed** bullet lists (top N items each).
  - Appends a summary entry to CHATGPT_LOG.md with counts and first few files.
  - Updates Master_Document.md "Last updated" line if present.
  - Tags the latest Snapshots row with Release_Version.
"""
import argparse, datetime as dt, os, subprocess, re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent

def read_version(p: Path) -> str:
    if not p.exists():
        return "0.5.0"
    return p.read_text(encoding="utf-8").strip()

def write_version(p: Path, v: str):
    p.write_text(v + "\n", encoding="utf-8")

def bump_semver(v: str, kind: str) -> str:
    m = re.match(r"(\d+)\.(\d+)\.(\d+)", v or "0.5.0")
    major, minor, patch = [int(m.group(i)) for i in range(1,4)] if m else [0,5,0]
    if kind == "major":
        major += 1; minor = 0; patch = 0
    elif kind == "minor":
        minor += 1; patch = 0
    else:
        patch += 1
    return f"{major}.{minor}.{patch}"

def run_audit():
    script = ROOT / "file_audit.py"
    if script.exists():
        subprocess.run(["python", str(script)], check=False)
    else:
        print("[warn] file_audit.py not found; skipping")

def get_latest_changes(top_n:int=12):
    """Return (snapshot_id, summary_dict) where summary = {
        'Added': [paths], 'Modified': [paths], 'Removed': [paths],
        'counts': {'Added': n1, 'Modified': n2, 'Removed': n3}
    }  If unavailable, returns (None, None).
    """
    idx = ROOT / "Master_Index.xlsx"
    if not idx.exists():
        return None, None
    try:
        xl = pd.ExcelFile(idx)
        if "Snapshots" not in xl.sheet_names or "Changes_Log" not in xl.sheet_names:
            return None, None
        snaps = pd.read_excel(idx, sheet_name="Snapshots")
        if snaps.empty:
            return None, None
        snap_id = snaps.iloc[-1]["Snapshot_ID"]
        log = pd.read_excel(idx, sheet_name="Changes_Log")
        log = log[log["Snapshot_ID"]==snap_id] if "Snapshot_ID" in log.columns else log.iloc[0:0]
        if log.empty:
            # Could be first run; treat as none
            return snap_id, {"Added":[], "Modified":[], "Removed":[], "counts":{"Added":0,"Modified":0,"Removed":0}}
        added = log[log["Change_Type"].str.lower()=="added"]["File_Path"].tolist()
        removed = log[log["Change_Type"].str.lower()=="removed"]["File_Path"].tolist()
        modified = log[log["Change_Type"].str.lower()=="modified"]["File_Path"].tolist()
        summary = {
            "Added": added[:top_n],
            "Modified": modified[:top_n],
            "Removed": removed[:top_n],
            "counts": {"Added": len(added), "Modified": len(modified), "Removed": len(removed)}
        }
        return snap_id, summary
    except Exception as e:
        print("[warn] could not read Master_Index.xlsx:", e)
        return None, None

def bullets(paths):
    return "\n".join(f"- `{p}`" for p in paths) if paths else "- (none)"

def update_changelog(v: str, note: str, snap_id: str, summary: dict):
    p = ROOT / "CHANGELOG.md"
    today = dt.datetime.now().strftime("%Y-%m-%d")
    if not p.exists():
        p.write_text("# Changelog\n\n## [Unreleased]\n\n", encoding="utf-8")

    counts = summary["counts"] if summary else {"Added":0,"Modified":0,"Removed":0}
    added_b = bullets(summary["Added"]) if summary else "- (none)"
    mod_b = bullets(summary["Modified"]) if summary else "- (none)"
    rem_b = bullets(summary["Removed"]) if summary else "- (none)"
    header_line = f"### Summary: {counts['Added']} added, {counts['Modified']} changed, {counts['Removed']} removed"
    snap_line = f"Snapshot: **{snap_id or 'n/a'}**"

    insert = f"""
## [{v}] - {today}
{header_line} — {snap_line}
{f"**Note:** {note}" if note else ""}

### Added
{added_b}

### Changed
{mod_b}

### Removed
{rem_b}

"""

    text = p.read_text(encoding="utf-8")
    if "## [Unreleased]" in text:
        text = text.replace("## [Unreleased]", "## [Unreleased]\n" + insert, 1)
    else:
        text = text + "\n" + insert
    p.write_text(text, encoding="utf-8")

def append_chatgpt_log(v: str, note: str, snap_id: str, summary: dict):
    p = ROOT / "CHATGPT_LOG.md"
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    if not p.exists():
        p.write_text("# ChatGPT Change Log\n", encoding="utf-8")
    counts = summary["counts"] if summary else {"Added":0,"Modified":0,"Removed":0}
    firsts = []
    for key in ("Added","Modified","Removed"):
        if summary and summary[key]:
            firsts.append(f"{key}: `{summary[key][0]}`" if summary[key] else f"{key}: (none)")
    firsts_str = "; ".join(firsts) if firsts else ""
    entry = f"""## {now}
- Release **{v}**; Snapshot: **{snap_id or 'n/a'}**; Added={counts['Added']} Changed={counts['Modified']} Removed={counts['Removed']}
- {note or 'No additional notes.'}
- Highlights: {firsts_str}
"""
    with open(p, "a", encoding="utf-8") as f:
        f.write(entry + "\n")

def touch_master_doc():
    p = ROOT / "Master_Document.md"
    if not p.exists():
        return
    text = p.read_text(encoding="utf-8")
    today = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    text = re.sub(r"(_Last updated: ).*?_", rf"\1{today}_", text, count=1)
    p.write_text(text, encoding="utf-8")

def tag_snapshot_version(v: str):
    idx = ROOT / "Master_Index.xlsx"
    if not idx.exists():
        return
    try:
        xl = pd.ExcelFile(idx)
        snaps = pd.read_excel(idx, sheet_name="Snapshots") if "Snapshots" in xl.sheet_names else None
        if snaps is None or snaps.empty:
            return
        if "Release_Version" not in snaps.columns:
            snaps["Release_Version"] = ""
        snaps.iloc[-1, snaps.columns.get_loc("Release_Version")] = v
        with pd.ExcelWriter(idx, engine="openpyxl", mode="a", if_sheet_exists="replace") as w:
            snaps.to_excel(w, index=False, sheet_name="Snapshots")
    except Exception as e:
        print("[warn] could not tag snapshot version:", e)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bump", choices=["patch","minor","major"], default="patch")
    ap.add_argument("--note", default="")
    ap.add_argument("--top", type=int, default=12, help="Max items to list per section")
    args = ap.parse_args()

    # 1) bump version
    ver_file = ROOT / "VERSION.txt"
    cur = read_version(ver_file)
    new = bump_semver(cur, args.bump)
    write_version(ver_file, new)

    # 2) run audit to generate a fresh snapshot & change list
    run_audit()

    # 3) load latest changes from Master_Index
    snap_id, summary = get_latest_changes(top_n=args.top)

    # 4) update docs
    update_changelog(new, args.note, snap_id, summary)
    append_chatgpt_log(new, args.note, snap_id, summary)
    touch_master_doc()
    tag_snapshot_version(new)

    print(f"[OK] Release {new} prepared. Snapshot {snap_id or 'n/a'} summarized into CHANGELOG and CHATGPT_LOG.")

if __name__ == "__main__":
    main()
