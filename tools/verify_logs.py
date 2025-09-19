# tools/verify_logs.py — verify all monthly CSVs under both roots
import os, sys
from config import LOCAL_ROOT, SHARE_ROOT
from common.integrity import verify_csv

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

def main():
    roots = [("LOCAL", LOCAL_ROOT), ("NETWORK", SHARE_ROOT)]
    bad = 0; total = 0
    for label, root in roots:
        print(f"\n== {label}: {root}")
        for p in _walk_month_csvs(root):
            total += 1
            ok, msg = verify_csv(p)
            print(f" - {os.path.relpath(p, root)}: {'PASS' if ok else 'FAIL'} ({msg})")
            if not ok: bad += 1
    print(f"\nSummary: {total-bad} PASS / {bad} FAIL / {total} files")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
