
import os, csv
from datetime import datetime
from .utils import local_ts_str
from config import LOCAL_ROOT, SHARE_ROOT

def ensure_dir(p):
    os.makedirs(p, exist_ok=True)

def month_csv_path(root, prefix):
    now = datetime.now()
    dirp = os.path.join(root, f"{now.year:04d}", f"{now.month:02d}")
    ensure_dir(dirp)
    return os.path.join(dirp, f"{now.year:04d}-{now.month:02d}_{prefix}.csv")

def read_header_rows(path: str):
    if not os.path.exists(path): return [], []
    with open(path, "r", encoding="utf-8", newline="") as f:
        rdr = csv.reader(f); hdr = next(rdr, []); rows = list(rdr)
    return hdr, rows

def write_row(path, headers, row):
    exists = os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if not exists:
            w.writerow(headers)
        w.writerow(row)

def update_csv_row(csv_path, desired_headers, entry_id, updates: dict, prefix_for_audit, reason: str, on_update=None):
    if not os.path.exists(csv_path): return False, "file not found"
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    if not rows: return False, "empty"

    hdr = rows[0]
    desired_set = { (h or "").strip() for h in desired_headers }
    extras = [h for h in hdr if (h or "").strip() not in desired_set]
    new_hdr = desired_headers[:] + extras

    def remap_row(row):
        m = { (h or "").strip(): i for i,h in enumerate(hdr) }
        return [ row[m[h]] if h in m and m[h] < len(row) else "" for h in new_hdr ]

    if [h.strip() for h in hdr] != [h.strip() for h in new_hdr]:
        new_rows = [new_hdr]
        for i in range(1, len(rows)): new_rows.append(remap_row(rows[i]))
        rows = new_rows; hdr = new_hdr; cur_idx = { (h or "").strip(): i for i,h in enumerate(hdr) }
    else:
        cur_idx = { (h or "").strip(): i for i,h in enumerate(hdr) }

    if "entry_id" not in cur_idx and "id" not in cur_idx: return False, "no entry_id column"
    key = "entry_id" if "entry_id" in cur_idx else "id"

    before = {}; after = {}; changed = False
    for i in range(1, len(rows)):
        r = rows[i]
        if cur_idx[key] < len(r) and r[cur_idx[key]] == entry_id:
            for k in updates.keys():
                if k in cur_idx and cur_idx[k] < len(r):
                    before[k] = r[cur_idx[k]]
            for k in updates.keys():
                if k not in cur_idx:
                    hdr.append(k)
                    cur_idx[k] = len(hdr) - 1
                    for ii in range(1, len(rows)): rows[ii].append("")
            for k,v in updates.items():
                r[cur_idx[k]] = v
            after = {k: r[cur_idx[k]] for k in updates.keys()}
            changed = True
            break

    if not changed: return False, "entry not found"

    tmp = csv_path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows[1:])
    os.replace(tmp, csv_path)

    if on_update: on_update(before, after)
    return True, "ok"

def network_csv(prefix: str) -> str:
    return month_csv_path(SHARE_ROOT, prefix)
