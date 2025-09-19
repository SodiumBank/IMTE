
import os, csv, glob
from datetime import datetime
from config import SHARE_ROOT

POSSIBLE_FILENAMES = ["calibration_master.csv", "Calibration_Master.csv", "CALIBRATION_MASTER.csv", "cal_master.csv", "CAL_MASTER.csv"]

def _parse_date(s):
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d"):
        try: return datetime.strptime((s or "").strip(), fmt)
        except Exception: pass
    return None

def _fmt(d):
    try: return d.strftime("%Y-%m-%d") if d else ""
    except Exception: return ""

def _find_master_file():
    # 1) Look for a flat file directly under SHARE_ROOT
    for name in POSSIBLE_FILENAMES:
        p = os.path.join(SHARE_ROOT, name)
        if os.path.exists(p): return p
    # 2) Fallback: latest month-bucketed CAL_MASTER file
    candidates = glob.glob(os.path.join(SHARE_ROOT, "*", "*", "*CAL_MASTER*.csv"))
    if not candidates: return None
    return max(candidates, key=os.path.getmtime)

def load_calibration_map():
    path = _find_master_file()
    out = {}
    if not path or not os.path.exists(path): return out
    with open(path, "r", encoding="utf-8", newline="") as f:
        rdr = csv.DictReader(f)
        # map flexible columns
        cols = {k.lower(): k for k in rdr.fieldnames or []}
        def pick(*names):
            for n in names:
                if n in cols: return cols[n]
            return None
        c_tag = pick("asset_tag","imte_asset","asset","imte","tag")
        c_last = pick("last","last_cal","lastcal","cal_last")
        c_due = pick("due","next_due","nextcal","cal_due")
        c_make = pick("make","manufacturer")
        c_model = pick("model")
        c_sn = pick("sn","serial","serial_number")
        c_cert = pick("cert_path","certificate","cert")
        for r in rdr:
            tag = (r.get(c_tag) or "").strip().upper() if c_tag else ""
            if not tag: continue
            last = _parse_date(r.get(c_last)) if c_last else None
            due  = _parse_date(r.get(c_due)) if c_due else None
            status = ""
            if due:
                days = (due - datetime.now()).days
                status = "EXPIRED" if days < 0 else ("DUE SOON" if days <= 30 else "OK")
            out[tag] = {
                "status": status, "last": _fmt(last), "due": _fmt(due),
                "make": r.get(c_make,"") if c_make else "",
                "model": r.get(c_model,"") if c_model else "",
                "sn": r.get(c_sn,"") if c_sn else "",
                "cert_path": r.get(c_cert,"") if c_cert else "",
            }
    return out
