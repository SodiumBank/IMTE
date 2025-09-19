# tools/resign_existing.py — (re)generate .sig files for existing monthly CSVs
import os, csv, argparse
from config import LOCAL_ROOT, SHARE_ROOT
from common.integrity import update_sig_for_csv, verify_csv

def _walk_month_csvs(root):
    paths = []
    if not os.path.isdir(root):
        return paths
    for y in sorted(os.listdir(root)):
        ypath = os.path.join(root, y)
        if not (len(y)==4 and y.isdigit() and os.path.isdir(ypath)): 
            continue
        for m in sorted(os.listdir(ypath)):
            mpath = os.path.join(ypath, m)
            if not (len(m)==2 and m.isdigit() and os.path.isdir(mpath)): 
                continue
            for csvname in sorted(os.listdir(mpath)):
                if csvname.lower().endswith(".csv"):
                    paths.append(os.path.join(mpath, csvname))
    return paths

def resign(csv_path, force=False):
    sig_path = csv_path + ".sig"
    if os.path.exists(sig_path) and not force:
        return "skipped (exists)"
    try:
        # remove existing .sig if present for clean rebuild
        if os.path.exists(sig_path):
            os.remove(sig_path)
        with open(csv_path, "r", encoding="utf-8", newline="") as f:
            rdr = csv.reader(f); rows = list(rdr)
        if not rows: 
            return "empty CSV"
        header = rows[0]
        for row in rows[1:]:
            update_sig_for_csv(csv_path, header, row)
        ok, msg = verify_csv(csv_path)
        return "OK" if ok else f"verify FAIL: {msg}"
    except Exception as e:
        return f"error: {e!r}"

def main():
    ap = argparse.ArgumentParser(description="(Re)sign IMTE logs")
    ap.add_argument("--force", action="store_true", help="overwrite existing .sig")
    args = ap.parse_args()

    roots = [("LOCAL", LOCAL_ROOT), ("NETWORK", SHARE_ROOT)]
    for label, root in roots:
        print(f"\n== {label}: {root}")
        for p in _walk_month_csvs(root):
            res = resign(p, force=args.force)
            rel = os.path.relpath(p, root)
            print(f" - {rel}: {res}")

if __name__ == "__main__":
    main()
