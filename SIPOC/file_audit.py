
"""
file_audit.py — creates a new snapshot in Master_Index.xlsx, compares to last snapshot,
logs Added/Removed/Modified, and refreshes Files_Current.

Usage:
    python file_audit.py [--base <path>] [--index <Master_Index.xlsx>]

Outputs:
    - Updates Master_Index.xlsx sheets: Snapshots, Files_Current, Changes_Log
    - Writes previous Files_Current to a new sheet: Files_Archive_<Snapshot_ID>
"""
import argparse, datetime as dt, hashlib, os, re
from pathlib import Path
import pandas as pd

def sha256sum(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def cat_from_ext(ext: str) -> str:
    ext = ext.lower()
    return {
        ".xlsx": "Workbook",
        ".csv": "Data Export",
        ".py": "Script",
        ".bat": "Script",
        ".json": "Config",
        ".txt": "Doc",
        ".md": "Doc",
        ".pdf": "Doc",
    }.get(ext, "Other")

def parse_version(name: str) -> str:
    m = re.search(r"[vV](\d+\.\d+(\.\d+)*)", name)
    return m.group(1) if m else ""

def scan(base: Path, snapshot_id: str, ts: str) -> pd.DataFrame:
    rows = []
    for p in base.rglob("*"):
        if p.is_file():
            rel = str(p.relative_to(base))
            rows.append({
                "Snapshot_ID": snapshot_id,
                "Timestamp": ts,
                "File_Path": rel,
                "File_Name": p.name,
                "Extension": p.suffix.lower(),
                "Category": cat_from_ext(p.suffix),
                "Version": parse_version(p.name),
                "Size_Bytes": p.stat().st_size,
                "Modified_Local": dt.datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                "SHA256": sha256sum(p),
                "Owner": "",
                "Status": "Active",
                "Supersedes": "",
                "Superseded_By": "",
                "Notes": ""
            })
    return pd.DataFrame(rows).sort_values(["Category","File_Name"]).reset_index(drop=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--index", default=str(Path(__file__).resolve().parent / "Master_Index.xlsx"))
    args = ap.parse_args()

    base = Path(args.base)
    index = Path(args.index)

    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    snap = dt.datetime.now().strftime("SNAP-%Y%m%d-%H%M%S")

    new_df = scan(base, snap, ts)

    # Load prior
    prior_df = None
    snapshots = pd.DataFrame(columns=["Snapshot_ID","Timestamp","Base_Path","Files_Count"])
    changes = pd.DataFrame(columns=["Snapshot_ID","Change_Type","File_Path","Old_SHA256","New_SHA256","Old_Size","New_Size","Old_Modified","New_Modified","Notes"])

    if index.exists():
        xl = pd.ExcelFile(index)
        if "Files_Current" in xl.sheet_names:
            prior_df = pd.read_excel(index, sheet_name="Files_Current")
        if "Snapshots" in xl.sheet_names:
            snapshots = pd.read_excel(index, sheet_name="Snapshots")
        if "Changes_Log" in xl.sheet_names:
            changes = pd.read_excel(index, sheet_name="Changes_Log")

    # Diff
    if prior_df is None or prior_df.empty:
        added = new_df
        removed = pd.DataFrame(columns=new_df.columns)
        modified = pd.DataFrame(columns=new_df.columns)
    else:
        prev = prior_df.set_index("File_Path")
        cur = new_df.set_index("File_Path")
        added_paths = sorted(set(cur.index) - set(prev.index))
        removed_paths = sorted(set(prev.index) - set(cur.index))
        common = sorted(set(prev.index) & set(cur.index))

        added = cur.loc[added_paths].reset_index() if added_paths else pd.DataFrame(columns=new_df.columns)
        removed = prev.loc[removed_paths].reset_index() if removed_paths else pd.DataFrame(columns=new_df.columns)

        mod_rows = []
        for fp in common:
            if str(prev.loc[fp]["SHA256"]) != str(cur.loc[fp]["SHA256"]):
                mod_rows.append((fp, prev.loc[fp], cur.loc[fp]))
        modified = pd.DataFrame([{
            **{"File_Path": fp},
            **{f"Old_{k}": (old[k] if k in old else "") for k in ["SHA256","Size_Bytes","Modified_Local"]},
            **{f"New_{k}": (new[k] if k in new else "") for k in ["SHA256","Size_Bytes","Modified_Local"]},
        } for fp, old, new in mod_rows])

        # Build Changes_Log entries
        for _, r in added.reset_index(drop=True).iterrows():
            changes.loc[len(changes)] = [snap, "Added", r["File_Path"], "", r["SHA256"], "", r["Size_Bytes"], "", r["Modified_Local"], ""]
        for _, r in removed.reset_index(drop=True).iterrows():
            changes.loc[len(changes)] = [snap, "Removed", r["File_Path"], r["SHA256"], "", r["Size_Bytes"], "", r["Modified_Local"], "", ""]
        for _, r in modified.reset_index(drop=True).iterrows():
            changes.loc[len(changes)] = [snap, "Modified", r["File_Path"], r["Old_SHA256"], r["New_SHA256"], r["Old_Size_Bytes"], r["New_Size_Bytes"], r["Old_Modified_Local"], r["New_Modified_Local"], ""]

    # Update snapshots
    snapshots = pd.concat([snapshots, pd.DataFrame([{
        "Snapshot_ID": snap, "Timestamp": ts, "Base_Path": str(base), "Files_Count": len(new_df)
    }])], ignore_index=True)

    # Write out
    with pd.ExcelWriter(index, engine="openpyxl", mode="a" if index.exists() else "w") as w:
        # archive prior
        if prior_df is not None and not prior_df.empty:
            prior_df.to_excel(w, index=False, sheet_name=f"Files_Archive_{snap}")
        # current + meta
        new_df.to_excel(w, index=False, sheet_name="Files_Current")
        snapshots.to_excel(w, index=False, sheet_name="Snapshots")
        changes.to_excel(w, index=False, sheet_name="Changes_Log")

    print(f"Snapshot {snap} complete. Files: {len(new_df)}. Added={len(added)} Removed={len(removed)} Modified={len(modified)}")

if __name__ == "__main__":
    main()
