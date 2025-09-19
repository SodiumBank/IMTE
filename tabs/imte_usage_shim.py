# tabs/imte_usage_shim.py — robust calibration reload (CSV synonyms) + missing method patch
from __future__ import annotations
import os, sys, csv, datetime
import tkinter as tk
from tkinter import ttk, messagebox

try:
    from tabs.imte_usage import IMTEUsageTab  # type: ignore
except Exception:
    IMTEUsageTab = None  # type: ignore

DATE_FORMATS = ["%Y-%m-%d","%m/%d/%Y","%m/%d/%y","%m-%d-%y","%Y/%m/%d","%d-%b-%Y"]

CAL_TAGS = {
    "asset": ["asset tag","asset","tag","gage number","gagenumber","gage_no","gage #","gage","instrument"],
    "make":  ["make","manufacturer","mfr","vendor"],
    "model": ["model","model #","model number"],
    "sn":    ["serial number","serialnumber","s/n","sn","serial"],
    "last":  ["last cal","last calibration","last calibration date","cal date","lastcaldate","date last calibrated"],
    "due":   ["next due","cal due","due date","next calibration due","next cal due","due"],
    "status":["status","active","in service","service status","cal status","cal_status"],
}

def _exe_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(sys.argv[0]))

def _cal_path():
    try:
        from config import SHARE_ROOT
    except Exception:
        SHARE_ROOT = None
    if SHARE_ROOT:
        return os.path.join(SHARE_ROOT, "Calibration_Master.csv")
    return os.path.join(_exe_dir(), "Calibration_Master.csv")

def _open_csv_any(path):
    for enc in ("utf-8","utf-8-sig","latin-1"):
        try:
            return open(path, "r", encoding=enc, newline="")
        except Exception:
            continue
    return open(path, "r", errors="ignore", newline="")

def _parse_date(s):
    s = (s or "").strip()
    if not s: return None
    for fmt in DATE_FORMATS:
        try: return datetime.datetime.strptime(s, fmt).date()
        except Exception: pass
    try: return datetime.date.fromisoformat(s[:10])
    except Exception: return None

def _pick(cols, names):
    cl = [c.lower() for c in cols]
    for n in names:
        if n in cl:
            return cols[cl.index(n)]
    for n in names:
        key = n.replace(" ","").replace("_","")
        for c in cols:
            if c.replace(" ","").replace("_","").lower() == key:
                return c
    return None

def _calc_status(last, due):
    if not due: return "UNKNOWN"
    today = datetime.date.today()
    if due < today: return "EXPIRED"
    if (due - today).days <= 30: return "DUE SOON"
    return "OK"

def _robust_load_cal_map():
    path = _cal_path()
    meta = {"path": path, "source": "root", "rows": 0}
    calmap = {}
    try:
        with _open_csv_any(path) as f:
            rows = list(csv.reader(f))
    except Exception:
        rows = []
    if not rows:
        return calmap, meta
    header = [h.strip().lower() for h in rows[0]]
    asset = _pick(header, [s.lower() for s in CAL_TAGS["asset"]])
    make  = _pick(header, [s.lower() for s in CAL_TAGS["make"]])
    model = _pick(header, [s.lower() for s in CAL_TAGS["model"]])
    sn    = _pick(header, [s.lower() for s in CAL_TAGS["sn"]])
    lastf = _pick(header, [s.lower() for s in CAL_TAGS["last"]])
    duef  = _pick(header, [s.lower() for s in CAL_TAGS["due"]])
    statf = _pick(header, [s.lower() for s in CAL_TAGS["status"]])
    idx = {name: i for i, name in enumerate(header)}

    def g(row, name):
        if not name: return ""
        i = idx.get(name, -1)
        return (row[i].strip() if 0 <= i < len(row) else "")

    for row in rows[1:]:
        tag = g(row, asset)
        if not tag: continue
        last = _parse_date(g(row, lastf))
        due  = _parse_date(g(row, duef))
        status = (g(row, statf) or "").strip().upper()
        if not status:
            status = _calc_status(last, due)
        calmap[tag.upper()] = {
            "asset": tag,
            "make": g(row, make),
            "model": g(row, model),
            "sn": g(row, sn),
            "last": last,
            "due": due,
            "status": status
        }
    meta["rows"] = len(calmap)
    return calmap, meta

def _shim_reload(self):
    try:
        self.calmap, self.calmeta = _robust_load_cal_map()
    except Exception:
        return
    try:
        if hasattr(self, "lbl_cal_file") and isinstance(self.lbl_cal_file, ttk.Label):
            meta = getattr(self, "calmeta", {}) or {}
            src  = meta.get('source','')
            path = meta.get('path','')
            rows = meta.get('rows',0)
            self.lbl_cal_file.config(text=f"Cal file: {src} • {path} ({rows} rows)")
    except Exception:
        pass
    try:
        if hasattr(self, "_update_preview"):
            self._update_preview()
    except Exception:
        pass

def _shim_refresh(self):
    try:
        from common.gagepack_export import prompt_and_export_from_dialog
    except Exception as e:
        try: messagebox.showerror("Calibration", f"Refresh helper unavailable: {e}")
        finally: return
    ok, msg, out_path = prompt_and_export_from_dialog(self, include_optional=True)
    if ok:
        try:
            _shim_reload(self)
        finally:
            try: messagebox.showinfo("Calibration", f"Calibration master refreshed:\n{out_path}")
            except Exception: pass
    else:
        if msg != "Cancelled":
            try: messagebox.showerror("Calibration", msg or "Refresh failed.")
            except Exception: pass

try:
    if IMTEUsageTab is not None:
        IMTEUsageTab._reload_cal = _shim_reload
        if not hasattr(IMTEUsageTab, "_refresh_cal_from_gagepack"):
            IMTEUsageTab._refresh_cal_from_gagepack = _shim_refresh  # type: ignore[attr-defined]
except Exception:
    pass
