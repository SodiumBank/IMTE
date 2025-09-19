
# tabs/bakeouts.py — Rebuilt, consistent with dual durations & all validations
__all__ = ["BakeoutsTab"]

import os, csv, datetime as _dt, uuid, subprocess, sys
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from config import SHARE_ROOT, LOCAL_ROOT

try:
    from common.version import APP_VERSION
except Exception:
    APP_VERSION = "0.0.0"

# Header (append-only; new fields at end for backward compat)
SPEC_HEADER = ["entry_id","ts","user","role","workstation","app_version",
               "mwo","oven_asset","temperature","start_ts","end_ts","comments",
               "approved_by","approved_ts","parent_entry_id","correction_reason",
               "serial_number","duration_min","duration_entered_min","duration_actual_min"]

def _now(): return _dt.datetime.now()
def _now_iso(): return _now().isoformat(timespec="seconds")

def _fmt_hhmm_local(iso_str):
    if not iso_str: return ""
    try: return _dt.datetime.fromisoformat(iso_str).strftime("%I:%M %p").lstrip("0")
    except Exception: return iso_str

def _ym_from_iso(iso_str):
    try:
        dt = _dt.datetime.fromisoformat(iso_str)
        return f"{dt.year:04d}", f"{dt.month:02d}"
    except Exception:
        dt = _now()
        return f"{dt.year:04d}", f"{dt.month:02d}"

def _month_paths_for_ts(ts_iso):
    y,m = _ym_from_iso(ts_iso or _now_iso())
    fn = f"{y}-{m}_BAKEOUTS.csv"
    return (os.path.join(LOCAL_ROOT,y,m,fn), os.path.join(SHARE_ROOT,y,m,fn))

def _ensure_dir(p): os.makedirs(os.path.dirname(p), exist_ok=True)

def _read_rows_one(path):
    for enc in ("utf-8","utf-8-sig","latin-1"):
        try:
            with open(path, "r", encoding=enc, newline="") as f:
                return list(csv.reader(f))
        except Exception:
            pass
    try:
        with open(path, "r", errors="ignore", newline="") as f:
            return list(csv.reader(f))
    except Exception:
        return []

def _read_two_paths_merged(loc, net):
    a = _read_rows_one(loc); b = _read_rows_one(net)
    if not a and not b: return [], []
    header = (a[0] if a else b[0]) if (a or b) else []
    seen, data = set(), []
    for rows in (a,b):
        if not rows: continue
        for r in rows[1:]:
            t = tuple(r)
            if t in seen: continue
            seen.add(t); data.append(r)
    return header, data

def _read_month_rows_merged_for_ts(ts_iso):
    loc, net = _month_paths_for_ts(ts_iso); return _read_two_paths_merged(loc, net)

def _sign(csv_path, header, row):
    try:
        from common.integrity import update_sig_for_csv
        update_sig_for_csv(csv_path, header, row)
    except Exception:
        pass

def _append_row_to_path(path, header_to_write, row):
    try:
        existed = os.path.exists(path)
        if existed:
            rows = _read_rows_one(path)
            actual_header = rows[0] if rows else header_to_write
        else:
            actual_header = header_to_write; _ensure_dir(path)
            with open(path, "a", encoding="utf-8", newline="") as f:
                csv.writer(f).writerow(header_to_write)
        with open(path, "a", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(row)
        _sign(path, actual_header, row)
    except Exception:
        pass

def _write_row_both_for_base_ts(header, row, base_ts_iso):
    loc, net = _month_paths_for_ts(base_ts_iso or _now_iso())
    for p in (loc, net): _append_row_to_path(p, header, row)

def _idxmap(header):
    idx = {c:-1 for c in SPEC_HEADER}
    for i,c in enumerate(header or []):
        k = (c or "").strip().lower()
        if k in idx: idx[k]=i
        if k=="approved by": idx["approved_by"]=i
        if k in ("approved time","approved at","approval_ts","approval time"): idx["approved_ts"]=i
        if k in ("parent","parent id","parentid"): idx["parent_entry_id"]=i
        if k in ("reason","type"): idx["correction_reason"]=i
    return idx

def _get(row, name, idxm):
    i = idxm.get(name,-1)
    if 0<=i<len(row): return row[i]
    # fallback by SPEC_HEADER index if header is old but rows have appended cols
    j = SPEC_HEADER.index(name)
    return row[j] if j < len(row) else ""

# ---- IMTE usage helpers for dropdowns and mapping ----
def _open_csv_any(path):
    for enc in ("utf-8","utf-8-sig","latin-1"):
        try:
            return open(path, "r", encoding=enc, newline="")
        except Exception:
            continue
    return open(path, "r", errors="ignore", newline="")

def _all_imte_files():
    files = []
    try:
        for y in sorted(os.listdir(LOCAL_ROOT)):
            if not y.isdigit(): continue
            ydir = os.path.join(LOCAL_ROOT, y)
            if not os.path.isdir(ydir): continue
            for m in sorted(os.listdir(ydir)):
                mdir = os.path.join(ydir, m)
                if not os.path.isdir(mdir): continue
                fn = os.path.join(mdir, f"{y}-{m}_IMTE.csv")
                if os.path.exists(fn): files.append(fn)
    except Exception:
        pass
    return files

def _load_cal_map_for_ovens():
    cand = []
    for name in ("calibration_master.csv","Calibration_Master.csv"):
        cand.append(os.path.join(SHARE_ROOT, name))
        cand.append(os.path.join(LOCAL_ROOT, name))
    cal = {}
    for p in cand:
        if not os.path.exists(p): continue
        try:
            with _open_csv_any(p) as f:
                r = csv.DictReader(f)
                for row in r:
                    tag = (row.get("Asset Tag") or row.get("asset") or row.get("Asset") or row.get("Tag") or "").strip()
                    if not tag: continue
                    make = (row.get("Make") or row.get("make") or "").strip()
                    model = (row.get("Model") or row.get("model") or "").strip()
                    t = (make + " " + model).lower()
                    is_oven = any(k in t for k in ["oven","bake","espec","despatch","blue m","memmert","binder","grieve","yamato","thermal","thermo","trio"])
                    cal[tag] = {"make":make, "model":model, "is_oven":is_oven}
        except Exception:
            continue
        break
    return cal

def _collect_dropdown_sources():
    mwos = set(); ovens = set()
    for fn in _all_imte_files()[-24:]:
        try:
            with _open_csv_any(fn) as f: rows = list(csv.reader(f))
            if not rows: continue
            hdr = [h.strip().lower() for h in rows[0]]
            def idx(name):
                try: return hdr.index(name)
                except ValueError: return -1
            im = idx("mwo"); ia = idx("asset")
            if im == -1: continue
            for row in rows[1:]:
                if im < len(row):
                    v = (row[im] or "").strip()
                    if v: mwos.add(v)
                if ia != -1 and ia < len(row):
                    ovens.add((row[ia] or "").strip())
        except Exception:
            pass
    # From existing bakeouts (current month)
    h, rows = _read_month_rows_merged_for_ts(_now_iso())
    idxm = _idxmap(h)
    for r in rows:
        mwos.add(_get(r,"mwo",idxm))
        ovens.add(_get(r,"oven_asset",idxm))
    # Filter ovens by calibration map (names suggest ovens) but keep Z-tags
    cal = _load_cal_map_for_ovens()
    oven_like = set()
    for a in ovens:
        if not a: continue
        if a in cal and cal[a].get("is_oven"):
            oven_like.add(a)
        elif a[0:1].upper()=="Z":
            oven_like.add(a)
    return sorted(x for x in mwos if x), sorted(x for x in oven_like if x)

def _collect_mwo_asset_map():
    m = {}
    # IMTE usage
    for fn in _all_imte_files()[-24:]:
        try:
            with _open_csv_any(fn) as f: rows = list(csv.reader(f))
            if not rows: continue
            hdr = [h.strip().lower() for h in rows[0]]
            def idx(name):
                try: return hdr.index(name)
                except ValueError: return -1
            im = idx("mwo"); ia = idx("asset")
            if im == -1 or ia == -1: continue
            for r in rows[1:]:
                if im < len(r) and ia < len(r):
                    mm = (r[im] or "").strip(); aa = (r[ia] or "").strip()
                    if mm and aa: m.setdefault(mm, set()).add(aa)
        except Exception:
            pass
    # From current bakeouts
    header, data = _read_month_rows_merged_for_ts(_now_iso())
    idxm = _idxmap(header)
    for r in data:
        mm = _get(r, "mwo", idxm); aa = _get(r, "oven_asset", idxm)
        if mm and aa: m.setdefault(mm, set()).add(aa)
    return {k: sorted(v) for k,v in m.items()}

def _mins_between(st_iso, et_iso):
    try:
        if not st_iso or not et_iso: return ""
        st = _dt.datetime.fromisoformat(st_iso)
        et = _dt.datetime.fromisoformat(et_iso)
        return str(int(max(0, (et - st).total_seconds() // 60)))
    except Exception:
        return ""

# ----------------- Main UI -----------------
class BakeoutsTab(ttk.Frame):
    def __init__(self, master, session):
        super().__init__(master); self.session = session

        top = ttk.LabelFrame(self, text="Bakeout Summary", padding=6); top.pack(fill="x", padx=8, pady=(8,4))

        # Inputs (top row)
        self.v_mwo = tk.StringVar(self); self.v_asset = tk.StringVar(self); self.v_temp = tk.StringVar(self); self.v_comments = tk.StringVar(self)
        ttk.Label(top, text="MWO").grid(row=0, column=0, sticky="w")
        self.cb_mwo = ttk.Combobox(top, textvariable=self.v_mwo, values=[], width=22, state="readonly"); self.cb_mwo.grid(row=1, column=0, sticky="w", padx=(0,10)); self.cb_mwo.bind("<<ComboboxSelected>>", self._on_mwo_changed)

        ttk.Label(top, text="Oven Asset").grid(row=0, column=1, sticky="w")
        self.cb_asset = ttk.Combobox(top, textvariable=self.v_asset, values=[], width=18, state="readonly"); self.cb_asset.grid(row=1, column=1, sticky="w", padx=(0,10))

        ttk.Label(top, text="S/N").grid(row=0, column=2, sticky="w")
        self.v_sn = tk.StringVar(self)
        ttk.Entry(top, textvariable=self.v_sn, width=14).grid(row=1, column=2, sticky="w", padx=(0,10))

        ttk.Label(top, text="Temp (°C)").grid(row=0, column=3, sticky="w")
        ttk.Entry(top, textvariable=self.v_temp, width=8).grid(row=1, column=3, sticky="w", padx=(0,10))

        ttk.Label(top, text="Duration (hr)").grid(row=0, column=4, sticky="w")
        self.v_duration = tk.StringVar(self)
        ttk.Entry(top, textvariable=self.v_duration, width=10).grid(row=1, column=4, sticky="w")

        ttk.Label(top, text="Start Time").grid(row=0, column=5, sticky="w")
        self.start_h = tk.Spinbox(top, from_=1, to=12, width=3, wrap=True); self.start_m = tk.Spinbox(top, from_=0, to=59, width=3, format="%02.0f", wrap=True); self.start_ap = ttk.Combobox(top, values=["AM","PM"], width=3)
        self.start_h.grid(row=1, column=5, sticky="w"); self.start_m.grid(row=1, column=5, padx=(40,0)); self.start_ap.grid(row=1, column=5, padx=(85,0))
        ttk.Button(top, text="Now", width=5, command=self._set_start_now).grid(row=1, column=5, sticky="e")

        ttk.Label(top, text="End Time").grid(row=0, column=6, sticky="w")
        self.end_h = tk.Spinbox(top, from_=1, to=12, width=3, wrap=True); self.end_m = tk.Spinbox(top, from_=0, to=59, width=3, format="%02.0f", wrap=True); self.end_ap = ttk.Combobox(top, values=["AM","PM"], width=3)
        self.end_h.grid(row=1, column=6, sticky="w"); self.end_m.grid(row=1, column=6, padx=(40,0)); self.end_ap.grid(row=1, column=6, padx=(85,0))
        ttk.Button(top, text="Now", width=5, command=self._set_end_now).grid(row=1, column=6, sticky="e")

        ttk.Label(top, text="Comments").grid(row=0, column=7, sticky="w")
        ttk.Entry(top, textvariable=self.v_comments, width=40).grid(row=1, column=7, sticky="w")

        # Commands
        cmd = ttk.Frame(self); cmd.pack(fill="x", padx=8, pady=(4,4))
        ttk.Button(cmd, text="Save New Entry", command=self.save).pack(side="left")
        ttk.Button(cmd, text="Edit Selected…", command=self._edit_selected_popup).pack(side="left", padx=(8,0))
        ttk.Button(cmd, text="Approve Selected", command=self._approve_selected).pack(side="left", padx=(8,0))
        ttk.Button(cmd, text="Reset", command=self.reset).pack(side="left", padx=(8,0))

        # Paned: vertical (table on top, search bottom)
        pan = ttk.Panedwindow(self, orient="vertical"); pan.pack(fill="both", expand=True, padx=8, pady=(0,8))
        left = ttk.Frame(pan); pan.add(left, weight=3)

        style = ttk.Style(self); 
        try: style.theme_use(style.theme_use())
        except Exception: pass
        style.configure("Bake.Compact.Treeview", rowheight=16, font=("Segoe UI", 9))
        style.configure("Bake.Compact.Treeview.Heading", font=("Segoe UI", 9, "bold"))

        cols = ("ts","mwo","oven_asset","sn","temp","dur_entered","dur_actual","start","end","approved","user")
        self.tree = ttk.Treeview(left, columns=cols, show="headings", height=14, style="Bake.Compact.Treeview")
        for c,w in (("ts",100),("mwo",120),("oven_asset",110),("sn",90),("temp",60),("dur_entered",90),("dur_actual",90),("start",100),("end",100),("approved",220),("user",100)):
            self.tree.heading(c, text=("DUR ENTERED (HR)" if c=="dur_entered" else ("DUR ACTUAL (HR)" if c=="dur_actual" else c.upper()))); self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("need", background="#ffcccc", foreground="#000000"); self.tree.tag_configure("ok", background="#ccffcc", foreground="#000000")
        y = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview); self.tree.configure(yscroll=y.set)
        self.tree.pack(side="left", fill="both", expand=True); y.pack(side="right", fill="y")

        # Right/bottom: MWO Search
        right = ttk.LabelFrame(pan, text="MWO Search", padding=6); pan.add(right, weight=2)
        sr = ttk.Frame(right); sr.pack(fill="x", pady=(0,6))
        ttk.Label(sr, text="MWO").pack(side="left")
        self.v_find_mwo = tk.StringVar(self)
        ttk.Entry(sr, textvariable=self.v_find_mwo, width=18).pack(side="left", padx=(6,0))
        ttk.Button(sr, text="Search", command=self._search_mwo).pack(side="left", padx=(6,0))
        self.sr_tree = ttk.Treeview(right, columns=("ts","asset","temp","start","end","approved","user"), show="headings", height=10, style="Bake.Compact.Treeview")
        for c,w in (("ts",110),("asset",110),("temp",60),("start",110),("end",110),("approved",200),("user",110)):
            self.sr_tree.heading(c, text=c.upper()); self.sr_tree.column(c, width=w, anchor="w")
        y2 = ttk.Scrollbar(right, orient="vertical", command=self.sr_tree.yview); self.sr_tree.configure(yscroll=y2.set)
        self.sr_tree.pack(side="left", fill="both", expand=True); y2.pack(side="right", fill="y")

        # Footer
        foot = ttk.Frame(self); foot.pack(fill="x", padx=8, pady=(0,8))
        ttk.Button(foot, text="Open Network Folder", command=self._open_share).pack(side="right", padx=(6,0))

        # Initial populate + refresh on tab select
        try:
            self._refresh_sources()
            self.master.bind("<<NotebookTabChanged>>", self._on_tab_changed)
        except Exception: pass

        # Defaults
        self._set_start_now(); self.end_h.delete(0,"end"); self.end_m.delete(0,"end"); self.end_ap.set("")
        self._refresh_list()

    # ---- helpers / events ----
    def _open_share(self):
        try:
            if os.path.isdir(SHARE_ROOT):
                if sys.platform.startswith("win"): os.startfile(SHARE_ROOT)
                else: subprocess.Popen(["xdg-open", SHARE_ROOT])
        except Exception: pass

    def reset(self):
        for v in (self.v_mwo, self.v_asset, self.v_temp, self.v_comments): v.set("")
        for v in (self.v_sn, self.v_duration): v.set("")
        self._set_start_now(); self.end_h.delete(0,"end"); self.end_m.delete(0,"end"); self.end_ap.set("")

    def _set_start_now(self):
        n = _now(); self.start_h.delete(0,"end"); self.start_h.insert(0, int(n.strftime("%I"))); self.start_m.delete(0,"end"); self.start_m.insert(0, n.strftime("%M")); self.start_ap.set(n.strftime("%p"))

    def _set_end_now(self):
        n = _now(); self.end_h.delete(0,"end"); self.end_h.insert(0, int(n.strftime("%I"))); self.end_m.delete(0,"end"); self.end_m.insert(0, n.strftime("%M")); self.end_ap.set(n.strftime("%p"))

    def _refresh_sources(self):
        try:
            cur_mwo = (self.v_mwo.get() or "").strip(); cur_asset = (self.v_asset.get() or "").strip()
            mwos, ovens = _collect_dropdown_sources(); self._mwo_asset_map = _collect_mwo_asset_map()
            self.cb_mwo["values"] = mwos
            assets_for_mwo = self._mwo_asset_map.get(cur_mwo, ovens if not cur_mwo else [])
            self.cb_asset["values"] = assets_for_mwo
            if cur_mwo in mwos: self.v_mwo.set(cur_mwo)
            if cur_asset in assets_for_mwo: self.v_asset.set(cur_asset)
            else: self.v_asset.set("")
        except Exception: pass

    def _on_tab_changed(self, event):
        try:
            nb = event.widget; cur = nb.nametowidget(nb.select())
            if cur is self:
                self._refresh_sources(); self._refresh_list()
        except Exception: pass

    def _on_mwo_changed(self, event=None):
        try:
            mwo = (self.v_mwo.get() or "").strip()
            mwos, ovens = _collect_dropdown_sources()
            if not hasattr(self, "_mwo_asset_map"): self._mwo_asset_map = _collect_mwo_asset_map()
            assets_for_mwo = self._mwo_asset_map.get(mwo, ovens if not mwo else [])
            self.cb_asset["values"] = assets_for_mwo
            if (self.v_asset.get() or "") not in assets_for_mwo: self.v_asset.set("")
        except Exception: pass

    # ---- data IO ----
    def save(self):
        mwo = (self.v_mwo.get() or "").strip(); asset = (self.v_asset.get() or "").strip(); temp = (self.v_temp.get() or "").strip()
        # basic required
        if not mwo or not asset: messagebox.showerror("Bakeouts", "MWO and Oven Asset are required."); return
        # enforce asset belongs to MWO
        try:
            if not hasattr(self, "_mwo_asset_map"): self._mwo_asset_map = _collect_mwo_asset_map()
            allowed = set(self._mwo_asset_map.get(mwo, []))
            if mwo and allowed and asset not in allowed:
                messagebox.showerror("Bakeouts", f"Oven asset '{asset}' is not tied to MWO '{mwo}'"); return
        except Exception: pass

        sn_hr = (self.v_sn.get() or "").strip(); dur_hr = (self.v_duration.get() or "").strip()
        missing = []
        if not sn_hr: missing.append("S/N")
        if not temp: missing.append("Temperature")
        if not dur_hr: missing.append("Duration (hr)")
        if not (self.start_ap.get() or "").strip(): missing.append("Start Time")
        if missing: messagebox.showerror("Bakeouts", "Missing required fields: " + ", ".join(missing)); return

        today = _now().date()
        try:
            sh, sm, sap = int(self.start_h.get() or "0"), int(self.start_m.get() or "0"), (self.start_ap.get() or "AM").upper()
            if not (1<=sh<=12) or not (0<=sm<=59): raise ValueError
            st = _dt.datetime(today.year, today.month, today.day, (0 if sh==12 else sh) + (12 if sap=="PM" and sh!=12 else 0), sm, 0).isoformat(timespec="seconds")
        except Exception:
            messagebox.showerror("Bakeouts", "Invalid start time."); return

        et = ""
        if (self.end_ap.get() or "").strip():
            try:
                eh, em, eap = int(self.end_h.get() or "0"), int(self.end_m.get() or "0"), (self.end_ap.get() or "AM").upper()
                if not (1<=eh<=12) or not (0<=em<=59): raise ValueError
                et = _dt.datetime(today.year, today.month, today.day, (0 if eh==12 else eh) + (12 if eap=="PM" and eh!=12 else 0), em, 0).isoformat(timespec="seconds")
            except Exception:
                messagebox.showerror("Bakeouts", "Invalid end time."); return

        ts = _now_iso()
        # convert hours -> minutes
        try:
            dur_min_val = int(round(float(dur_hr) * 60.0)) if dur_hr else ""
        except Exception:
            messagebox.showerror("Bakeouts", "Duration must be a number (hours)."); return

        row = [uuid.uuid4().hex[:12], ts, getattr(self.session,"username",""), getattr(self.session,"role",""), getattr(self.session,"workstation",""), APP_VERSION,
               mwo, asset, temp, st, et, (self.v_comments.get() or "").strip(), "", "", "", "",
               sn_hr, str(dur_min_val) if isinstance(dur_min_val, int) else (dur_hr or ""),  # legacy duration_min
               str(dur_min_val) if isinstance(dur_min_val, int) else (dur_hr or ""),         # duration_entered_min
               ""                                                                            # duration_actual_min
        ]
        _write_row_both_for_base_ts(SPEC_HEADER, row, ts)
        self._refresh_list(); messagebox.showinfo("Bakeouts", "New entry saved.")

    def _read_effective_rows(self):
        header, data = _read_month_rows_merged_for_ts(_now_iso())
        if not header: return header, []
        idxm = _idxmap(header)
        base = {}
        for r in data:
            pid = _get(r, "parent_entry_id", idxm)
            if pid: continue
            eid = _get(r, "entry_id", idxm)
            base[eid] = {
                "entry_id": eid, "ts": _get(r,"ts",idxm), "user": _get(r,"user",idxm),
                "mwo": _get(r,"mwo",idxm), "oven_asset": _get(r,"oven_asset",idxm),
                "temperature": _get(r,"temperature",idxm), "start_ts": _get(r,"start_ts",idxm),
                "end_ts": _get(r,"end_ts",idxm), "comments": _get(r,"comments",idxm),
                "approved_by": _get(r,"approved_by",idxm), "approved_ts": _get(r,"approved_ts",idxm),
                "serial_number": _get(r,"serial_number",idxm), "duration_min": _get(r,"duration_min",idxm),
                "duration_entered_min": _get(r,"duration_entered_min",idxm), "duration_actual_min": _get(r,"duration_actual_min",idxm),
                "voided": False,
            }
        for r in data:
            pid = _get(r, "parent_entry_id", idxm)
            if not pid or pid not in base: continue
            reason = (_get(r, "correction_reason", idxm) or "").strip().lower()
            if reason.startswith("void"):
                base[pid]["voided"]=True; continue
            for k in ("end_ts","comments","temperature","approved_by","approved_ts","serial_number","duration_min","duration_entered_min","duration_actual_min"):
                v = _get(r, k, idxm)
                if v: base[pid][k]=v
        out = [v for v in base.values() if not v.get("voided")]
        out.sort(key=lambda x: x["ts"], reverse=True)
        return header, out

    def _refresh_list(self):
        _, rows = self._read_effective_rows()
        for i in self.tree.get_children(): self.tree.delete(i)
        def _to_hr(m):
            try: return f"{(float(m)/60.0):.1f}" if m else ""
            except Exception: return m
        for rec in rows:
            tag = "ok" if (rec.get("approved_by") or "").strip() else "need"
            approved_cell = f"APPROVED — {rec.get('approved_by')} ({_fmt_hhmm_local(rec.get('approved_ts',''))})" if rec.get("approved_by") else ""
            min_ent = (rec.get("duration_entered_min") or rec.get("duration_min") or "")
            min_act = (rec.get("duration_actual_min") or "")  # stays blank until calculated
            vals = (
                _fmt_hhmm_local(rec.get("ts","")),
                rec.get("mwo",""),
                rec.get("oven_asset",""),
                rec.get("serial_number",""),
                rec.get("temperature",""),
                _to_hr(min_ent),
                _to_hr(min_act),
                _fmt_hhmm_local(rec.get("start_ts","")),
                _fmt_hhmm_local(rec.get("end_ts","")),
                approved_cell,
                rec.get("user",""),
            )
            self.tree.insert("", "end", iid=rec.get("entry_id",""), values=vals, tags=(tag,))

    def _approve_selected(self):
        sel = self.tree.focus()
        if not sel: messagebox.showwarning("Approve", "Select an entry to approve."); return
        # Prevent self-approval
        header, rows = self._read_effective_rows(); base_ts = ""; creator = ""; rec_row = None
        for r in rows:
            if r.get("entry_id")==sel:
                base_ts = r.get("ts"); creator = (r.get("user") or ""); rec_row = r; break
        curr_user = (getattr(self.session,"username","") or "").strip().lower()
        if (creator or "").strip().lower() == curr_user:
            messagebox.showerror("Approve", "You cannot approve your own entry."); return
        # Require end time/date
        if not (rec_row.get("end_ts") or "").strip():
            messagebox.showerror("Approve", "Cannot approve without an End time/date. Please add an End time first."); return
        # Enforce required fields
        missing = []
        for name, label in (("mwo","MWO"),("oven_asset","Oven Asset"),("serial_number","S/N"),("temperature","Temperature"),("start_ts","Start Time"),("end_ts","End Time")):
            if not (rec_row.get(name) or "").strip(): missing.append(label)
        if missing:
            messagebox.showerror("Approve", "Missing required fields: " + ", ".join(missing)); return
        # Ensure actual duration exists; compute if missing
        if not (rec_row.get("duration_actual_min") or rec_row.get("duration_min") or "").strip():
            st = (rec_row.get("start_ts") or "").strip(); et = (rec_row.get("end_ts") or "").strip()
            try:
                dmin = int(max(0, (_dt.datetime.fromisoformat(et) - _dt.datetime.fromisoformat(st)).total_seconds() // 60)) if (st and et) else 0
            except Exception:
                dmin = 0
            if dmin > 0:
                corr = [uuid.uuid4().hex[:12], _now_iso(), getattr(self.session,"username",""), getattr(self.session,"role",""), getattr(self.session,"workstation",""), APP_VERSION,
                        "", "", "", "", "", "", "", "", sel, "set_duration_actual", "", str(dmin), "", str(dmin)]
                _write_row_both_for_base_ts(SPEC_HEADER, corr, base_ts or _now_iso())
                # update local rec_row for immediate UI
                rec_row["duration_actual_min"] = str(dmin)
            else:
                messagebox.showerror("Approve", "Missing required fields: Duration"); return
        # PIN gate
        pin = simpledialog.askstring("Approve Bakeout", "Enter PIN:", show="*")
        if pin is None: return
        if hasattr(self.session, "verify_pin"):
            try:
                if not self.session.verify_pin(pin): messagebox.showerror("Approve","PIN invalid."); return
            except Exception: pass
        # Write approval row
        ts = _now_iso(); approver = getattr(self.session,"username","")
        row = [uuid.uuid4().hex[:12], ts, approver, getattr(self.session,"role",""), getattr(self.session,"workstation",""), APP_VERSION,
               "", "", "", "", "", "", approver, ts, sel, "approval", "", "", "", ""]
        _write_row_both_for_base_ts(SPEC_HEADER, row, base_ts or ts)
        try:
            vals = list(self.tree.item(sel,"values"))
            if len(vals)>=11: vals[9] = f"APPROVED — {approver} ({_fmt_hhmm_local(ts)})"
            self.tree.item(sel, values=tuple(vals), tags=("ok",))
        except Exception: pass
        self._refresh_list(); messagebox.showinfo("Approve", "Entry approved.")

    def _edit_selected_popup(self):
        sel = self.tree.focus()
        if not sel: messagebox.showwarning("Bakeouts", "Select an entry first."); return
        # Block edit if already approved
        header, rows = self._read_effective_rows()
        approved = False; base_ts = ""
        for r in rows:
            if r.get("entry_id")==sel:
                approved = bool(r.get("approved_by")); base_ts = r.get("ts"); break
        if approved:
            messagebox.showerror("Bakeouts", "Approved entries cannot be edited."); return

        win = tk.Toplevel(self); win.title("Edit Bakeout"); win.grab_set(); win.resizable(False, False)
        ttk.Label(win, text="End Time").grid(row=0, column=0, sticky="e")
        eh = tk.Spinbox(win, from_=1, to=12, width=3, wrap=True); em = tk.Spinbox(win, from_=0, to=59, width=3, format="%02.0f", wrap=True); eap = ttk.Combobox(win, values=["AM","PM"], width=4)
        ttk.Button(win, text="Now", command=lambda: self._fill_now(eh, em, eap)).grid(row=0, column=3, padx=(6,0))
        eh.grid(row=0, column=1, sticky="w"); em.grid(row=0, column=1, padx=(40,0)); eap.grid(row=0, column=1, padx=(85,0))

        v_temp = tk.StringVar(value=""); v_comments = tk.StringVar(value="")
        ttk.Label(win, text="Temp (°C)").grid(row=1, column=0, sticky="e"); ttk.Entry(win, textvariable=v_temp, width=10).grid(row=1, column=1, sticky="w")
        ttk.Label(win, text="Comments").grid(row=2, column=0, sticky="e"); ttk.Entry(win, textvariable=v_comments, width=40).grid(row=2, column=1, columnspan=3, sticky="w")

        def do_save():
            today = _now().date(); end_ts = ""
            if (eap.get() or "").strip():
                try:
                    h=int(eh.get() or "0"); m=int(em.get() or "0"); ap=(eap.get() or "AM").upper()
                    if not (1<=h<=12) or not (0<=m<=59): raise ValueError
                    end_ts = _dt.datetime(today.year, today.month, today.day, (0 if h==12 else h) + (12 if ap=="PM" and h!=12 else 0), m, 0).isoformat(timespec="seconds")
                except Exception: messagebox.showerror("Bakeouts","Invalid End time."); return
            ts = _now_iso()
            # Write end-time correction row first
            row = [uuid.uuid4().hex[:12], ts, getattr(self.session,"username",""), getattr(self.session,"role",""), getattr(self.session,"workstation",""), APP_VERSION,
                   "", "", (v_temp.get() or "").strip(), "", end_ts, (v_comments.get() or "").strip(), "", "", sel, "end", "", ""]
            _write_row_both_for_base_ts(SPEC_HEADER, row, base_ts or ts)
            # Compute and write actual duration now
            try:
                header_eff, rows_eff = self._read_effective_rows()
                st = ""
                for rr in rows_eff:
                    if rr.get("entry_id")==sel:
                        st = rr.get("start_ts") or ""; break
                if st and end_ts:
                    dmin = int(max(0, (_dt.datetime.fromisoformat(end_ts) - _dt.datetime.fromisoformat(st)).total_seconds() // 60))
                    if dmin > 0:
                        corr = [uuid.uuid4().hex[:12], ts, getattr(self.session,"username",""), getattr(self.session,"role",""), getattr(self.session,"workstation",""), APP_VERSION,
                                "", "", "", "", "", "", "", "", sel, "set_duration_actual", "", str(dmin), "", str(dmin)]
                        _write_row_both_for_base_ts(SPEC_HEADER, corr, base_ts or ts)
            except Exception: pass
            self._refresh_list(); win.destroy(); messagebox.showinfo("Bakeouts","Changes saved.")

        ttk.Button(win, text="Save Changes", command=do_save).grid(row=3, column=0, columnspan=2, pady=(8,0))
        ttk.Button(win, text="Cancel", command=win.destroy).grid(row=3, column=2, pady=(8,0))

    def _search_mwo(self):
        q = (self.v_find_mwo.get() or "").strip().lower()
        self.sr_tree.delete(*self.sr_tree.get_children())
        if not q: return
        header, rows = self._read_effective_rows()
        out = []
        for r in rows:
            if ((r.get("mwo") or "").strip().lower()) == q:
                approved = ""
                if r.get("approved_by"):
                    approved = f"APPROVED — {r.get('approved_by', '')} ({_fmt_hhmm_local(r.get('approved_ts', ''))})"
                out.append((
                    _fmt_hhmm_local(r.get("ts","")),
                    r.get("oven_asset",""),
                    r.get("temperature",""),
                    _fmt_hhmm_local(r.get("start_ts","")),
                    _fmt_hhmm_local(r.get("end_ts","")),
                    approved,
                    r.get("user",""),
                ))
        for vals in out: self.sr_tree.insert("", "end", values=vals)

    def _fill_now(self, sp_h, sp_m, sp_ap):
        n = _now(); sp_h.delete(0,"end"); sp_h.insert(0, int(n.strftime("%I"))); sp_m.delete(0,"end"); sp_m.insert(0, n.strftime("%M")); sp_ap.set(n.strftime("%p"))
