# common/resync.py
import os, csv, glob
from typing import Dict, List
from config import LOCAL_ROOT, SHARE_ROOT

def _rows_by_id(path: str) -> Dict[str, list]:
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8", newline="") as f:
        rdr = csv.reader(f)
        rows = list(rdr)
        if not rows: return {}
        hdr, data = rows[0], rows[1:]
        idx = {h:i for i,h in enumerate(hdr)}
        out = {}
        for r in data:
            eid_idx = idx.get("entry_id", -1)
            eid = r[eid_idx] if eid_idx != -1 and eid_idx < len(r) else ""
            if eid: out[eid] = r
        return out

def _read_hdr_rows(path: str):
    if not os.path.exists(path):
        return None, []
    with open(path, "r", encoding="utf-8", newline="") as f:
        rdr = csv.reader(f); rows = list(rdr)
        if not rows: return None, []
        return rows[0], rows[1:]

def _write_hdr_rows(path: str, hdr: list, rows: List[list]):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
    os.replace(tmp, path)

def resync_month(yyyy: str, mm: str):
    month_local = os.path.join(LOCAL_ROOT, yyyy, mm)
    month_net = os.path.join(SHARE_ROOT, yyyy, mm)
    if not os.path.isdir(month_local): return []
    os.makedirs(month_net, exist_ok=True)
    merged = []
    for local_csv in glob.glob(os.path.join(month_local, f"{yyyy}-{mm}_*.csv")):
        base = os.path.basename(local_csv)
        net_csv = os.path.join(month_net, base)
        lhdr, lrows = _read_hdr_rows(local_csv)
        if lhdr is None: continue
        if not os.path.exists(net_csv):
            _write_hdr_rows(net_csv, lhdr, lrows)
            merged.append((base, "copied_local_to_network"))
            continue
        nhdr, nrows = _read_hdr_rows(net_csv)
        if nhdr is None:
            _write_hdr_rows(net_csv, lhdr, lrows)
            merged.append((base, "replaced_empty_network"))
            continue
        # Merge by entry_id
        def get_idx(hdr, col):
            try: return hdr.index(col)
            except ValueError: return -1
        li = {r[get_idx(lhdr, "entry_id")] for r in lrows if get_idx(lhdr, "entry_id") != -1 and get_idx(lhdr, "entry_id") < len(r)}
        ni = {r[get_idx(nhdr, "entry_id")] for r in nrows if get_idx(nhdr, "entry_id") != -1 and get_idx(nhdr, "entry_id") < len(r)}
        to_add = [r for r in lrows if (get_idx(lhdr, "entry_id") != -1 and get_idx(lhdr, "entry_id") < len(r) and r[get_idx(lhdr, "entry_id")] not in ni)]
        all_rows = nrows + to_add
        _write_hdr_rows(net_csv, nhdr, all_rows)
        merged.append((base, f"added_{len(to_add)}_rows"))
    return merged
