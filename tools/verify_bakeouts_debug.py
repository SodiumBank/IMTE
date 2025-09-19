# tools/verify_bakeouts_debug.py
# Quick helper: print approval overlays for a given entry_id and base ts
import sys, os, csv, datetime
from config import LOCAL_ROOT, SHARE_ROOT

def ym_for_iso(iso):
    try: dt = datetime.datetime.fromisoformat(iso)
    except Exception: dt = datetime.datetime.now()
    return f"{dt.year:04d}", f"{dt.month:02d}"

def find_paths_for_ts(ts):
    y,m = ym_for_iso(ts)
    fname = f"{y}-{m}_BAKEOUTS.csv"
    return (os.path.join(LOCAL_ROOT, y, m, fname), os.path.join(SHARE_ROOT, y, m, fname))

def read_rows(path):
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            return list(csv.reader(f))
    except Exception:
        return []

def idxmap(header):
    cols = ["entry_id","ts","user","role","workstation","app_version",
            "mwo","oven_asset","temperature","start_ts","end_ts","comments",
            "approved_by","approved_ts","parent_entry_id","correction_reason"]
    aliases = {
        "approved_by":["approved_by","approved by","approver","approveduser","approved"],
        "approved_ts":["approved_ts","approved time","approved_at","approved at","approval_ts","approval time","approval_at"],
        "parent_entry_id":["parent_entry_id","parent id","parentid","parent"],
        "correction_reason":["correction_reason","reason","change_reason","type"]
    }
    m = {c:-1 for c in cols}
    for i, c in enumerate(header or []):
        k = c.strip().lower()
        for t, al in aliases.items():
            if k in [a.lower() for a in al]: m[t]=i
        if c in m: m[c]=i
    return m

def get(r, name, m):
    i = m.get(name,-1)
    if 0<=i<len(r): return r[i]
    spec = ["entry_id","ts","user","role","workstation","app_version",
            "mwo","oven_asset","temperature","start_ts","end_ts","comments",
            "approved_by","approved_ts","parent_entry_id","correction_reason"]
    j = spec.index(name)
    return r[j] if j < len(r) else ""

def main():
    if len(sys.argv)<3:
        print("Usage: python tools/verify_bakeouts_debug.py <entry_id> <base_ts_iso>")
        sys.exit(1)
    eid = sys.argv[1]; base_ts = sys.argv[2]
    loc, net = find_paths_for_ts(base_ts)
    for label, p in (("LOCAL", loc), ("NETWORK", net)):
        print(f"\n== {label}: {p}")
        rows = read_rows(p)
        if not rows: print("  (no file)"); continue
        m = idxmap(rows[0]); hits = []
        for r in rows[1:]:
            if get(r,"parent_entry_id",m)==eid and (get(r,"correction_reason",m) or "").lower().startswith("approval"):
                hits.append(r)
        if not hits: print("  (no approval overlays for that entry)")
        else:
            for r in hits: print("  ", r)
    print("\nDone.")
if __name__ == "__main__":
    main()
