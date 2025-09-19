# tabs/imte_usage.py — Split view + ultra-compact rows + MWO backsearch (all IMTE logs)
# Keeps prototype-compatible calibration (DictReader, Asset Tag/Cal Date/Cal Due synonyms) and v0.9.3 layout.
import os, csv, datetime, uuid, subprocess, sys
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from config import SHARE_ROOT, LOCAL_ROOT
try:
    from common.version import APP_VERSION
except Exception:
    APP_VERSION = "0.0.0"

DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%m-%d-%y", "%Y/%m/%d"]

def parse_date(s):
    s = (s or "").strip()
    if not s: return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except Exception:
            continue
    try:
        return datetime.date.fromisoformat(s[:10])
    except Exception:
        return None

def fmt_date(d):
    return d.strftime("%Y-%m-%d") if d else ""

def calc_status(last, due):
    if not due: return "UNKNOWN"
    today = datetime.date.today()
    if due < today: return "EXPIRED"
    if (due - today).days <= 30: return "DUE SOON"
    return "OK"

def network_online():
    try:
        return os.path.isdir(SHARE_ROOT) and os.access(SHARE_ROOT, os.R_OK)
    except Exception:
        return False


def cal_path():
    """Return (path, src) for Calibration_Master.csv; prefer network (SHARE_ROOT), fallback to app root."""
    import os, sys
    try:
        from config import SHARE_ROOT
    except Exception:
        SHARE_ROOT = None
    app_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
    # Network first
    if SHARE_ROOT:
        net_path = os.path.join(SHARE_ROOT, "Calibration_Master.csv")
        if os.path.exists(net_path):
            return net_path, "network"
        else:
            # Prefer network path even if not created yet
            return net_path, "network"
    # Fallback to app root
    for name in ("Calibration_Master.csv","calibration_master.csv"):
        p = os.path.join(app_dir, name)
        if os.path.exists(p):
            return p, "root"
    return os.path.join(app_dir, "Calibration_Master.csv"), "root"
def open_csv_any(path):
    for enc in ("utf-8","utf-8-sig","latin-1"):
        try:
            return open(path, "r", encoding=enc, newline="")
        except Exception:
            continue
    return open(path, "r", errors="ignore", newline="")

def load_cal_map():
    path, src = cal_path()
    meta = {"path": path or "", "source": src, "rows": 0}
    calmap = {}
    if not path: return calmap, meta
    try:
        with open_csv_any(path) as f:
            rdr = csv.DictReader(f)
            fields = { (k or "").strip().lower(): k for k in (rdr.fieldnames or []) }
            def pick(*opts, default=None):
                for o in opts:
                    if o in fields: return fields[o]
                return default
            at = pick("asset tag","assettag","asset","imte","equipment","id", default="asset tag")
            lc = pick("cal date","last cal","lastcaldate","last_cal_date","last_cal","last date","last_date", default="cal date")
            dd = pick("cal due","due date","duedate","due_date","next due","next calibration due", default="cal due")
            mk = pick("make","manufacturer","mfr", default="make")
            md = pick("model","model no","model#", default="model")
            sn = pick("s/n","serial","serial number","serial_number", default="s/n")
            es = pick("status","active","in service","service status", default=None)
            cs = pick("cal status","cal_status", default=None)
            # Build map
            for row in rdr:
                tag_raw = (row.get(at,"") or "").strip()
                if not tag_raw: continue
                tag_key = tag_raw.strip().upper()
                last = parse_date(row.get(lc,"") or "")
                due  = parse_date(row.get(dd,"") or "")
                equip_status = (row.get(es,"") or "").strip()
                cal_status = (row.get(cs,"") or "").strip().upper() if cs else ""
                if not cal_status: cal_status = calc_status(last, due)
                calmap[tag_key] = {
                    "asset": tag_raw,
                    "last": last,
                    "due": due,
                    "status": cal_status,
                    "equip_status": equip_status,
                    "make": (row.get(mk,"") or "").strip(),
                    "model": (row.get(md,"") or "").strip(),
                    "sn": (row.get(sn,"") or "").strip(),
                }
            meta["rows"] = len(calmap)
    except Exception:
        pass
    return calmap, meta

def month_paths():
    today = datetime.date.today()
    yyyy, mm = f"{today.year:04d}", f"{today.month:02d}"
    fname = f"{yyyy}-{mm}_IMTE.csv"
    return (os.path.join(LOCAL_ROOT, yyyy, mm, fname),
            os.path.join(SHARE_ROOT, yyyy, mm, fname))

def ensure_dir(p): os.makedirs(os.path.dirname(p), exist_ok=True)

def find_all_imte_csvs():
    """Return a dict of {YYYY-MM: (path, source)} preferring network over local when both exist."""
    files = {}
    def scan_root(root, source):
        try:
            years = [d for d in os.listdir(root) if d.isdigit() and len(d)==4]
        except Exception:
            return
        for y in years:
            ypath = os.path.join(root, y)
            if not os.path.isdir(ypath): continue
            try:
                months = [d for d in os.listdir(ypath) if d.isdigit() and len(d)==2]
            except Exception:
                continue
            for m in months:
                mpath = os.path.join(ypath, m)
                if not os.path.isdir(mpath): continue
                fname = f"{y}-{m}_IMTE.csv"
                fpath = os.path.join(mpath, fname)
                if os.path.exists(fpath):
                    key = f"{y}-{m}"
                    if key not in files or source == "network":
                        files[key] = (fpath, source)
    scan_root(LOCAL_ROOT, "local")
    scan_root(SHARE_ROOT, "network")
    return dict(sorted(files.items(), key=lambda kv: kv[0]))

def read_rows(path):
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            return list(csv.reader(f))
    except Exception:
        try:
            with open(path, "r", encoding="latin-1", newline="") as f:
                return list(csv.reader(f))
        except Exception:
            return []

class IMTEUsageTab(ttk.Frame):
    def __init__(self, master, session):
        super().__init__(master)
        self.session = session
        self.calmap, self.calmeta = load_cal_map()

        # Preview
        pv = ttk.LabelFrame(self, text="Calibration Preview", padding=6); pv.pack(fill="x", padx=8, pady=(8,4))
        pv.grid_columnconfigure(2, weight=1)
        self.lbl_status = ttk.Label(pv, text="Status: —", width=20)
        self.lbl_last   = ttk.Label(pv, text="Last: —", width=20)
        self.lbl_due    = ttk.Label(pv, text="Due: —", width=20)
        self.lbl_make   = ttk.Label(pv, text="Make: —", width=24)
        self.lbl_model  = ttk.Label(pv, text="Model: —", width=24)
        self.lbl_sn     = ttk.Label(pv, text="SN: —", width=20)
        self.lbl_status.grid(row=0, column=0, sticky="w", padx=(2,12))
        self.lbl_last.grid(row=0, column=1, sticky="w", padx=(2,12))
        self.lbl_due.grid(row=0, column=2, sticky="w", padx=(2,12))
        self.lbl_make.grid(row=1, column=0, sticky="w", padx=(2,12), pady=(4,0))
        self.lbl_model.grid(row=1, column=1, sticky="w", padx=(2,12), pady=(4,0))
        self.lbl_sn.grid(row=1, column=2, sticky="w", padx=(2,12), pady=(4,0))
        # Refresh Cal Data from GAGEpack/CSV and reload
        self.btn_refresh_cal = ttk.Button(pv, text="Refresh Cal Data…", command=self._refresh_cal_from_gagepack)
        self.btn_refresh_cal.grid(row=0, column=3, sticky="e", padx=(6,0), pady=(2,0))

        # Commands
        cmd = ttk.Frame(self); cmd.pack(fill="x", padx=8, pady=(0,4))
        ttk.Button(cmd, text="Save (Enter)", command=self.save).pack(side="left")
        ttk.Button(cmd, text="Reset (Esc)", command=self.reset).pack(side="left", padx=(6,0))

        # Inputs
        form = ttk.LabelFrame(self, text="Log Entry", padding=8); form.pack(fill="x", padx=8, pady=(0,8))
        self.v_mwo = tk.StringVar(master=self)
        self.v_asset = tk.StringVar(master=self)
        self.v_comments = tk.StringVar(master=self)
        ttk.Label(form, text="MWO").grid(row=0, column=0, sticky="w")
        ttk.Entry(form, textvariable=self.v_mwo, width=22).grid(row=1, column=0, sticky="w", padx=(0,12))
        ttk.Label(form, text="IMTE Asset").grid(row=0, column=1, sticky="w")
        e_asset = ttk.Entry(form, textvariable=self.v_asset, width=22); e_asset.grid(row=1, column=1, sticky="w", padx=(0,12))
        self.v_asset.trace_add("write", lambda *_: self._update_preview())
        ttk.Label(form, text="Comments").grid(row=0, column=2, sticky="w")
        ttk.Entry(form, textvariable=self.v_comments, width=48).grid(row=1, column=2, columnspan=2, sticky="w")

        # Split view
        pan = ttk.Panedwindow(self, orient="horizontal"); pan.pack(fill="both", expand=True, padx=8, pady=(0,8))

        # Left pane: current-month ultra-compact table
        left = ttk.Frame(pan)
        style = ttk.Style(self)
        try: style.theme_use(style.theme_use())
        except Exception: pass
        style.configure("UltraUltra.Treeview", rowheight=14, font=("Segoe UI", 8))
        style.configure("UltraUltra.Treeview.Heading", font=("Segoe UI", 8, "bold"))

        lstf = ttk.Frame(left); lstf.pack(fill="both", expand=True)
        cols = ("entry_id","ts","user","mwo","asset","cal_status","approval")
        self.tree = ttk.Treeview(lstf, columns=cols, show="headings", height=14, style="UltraUltra.Treeview")
        for c,w in (("entry_id",72),("ts",126),("user",110),("mwo",110),("asset",110),("cal_status",78),("approval",92)):
            self.tree.heading(c, text=c.upper()); self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("odd",  background="#f2f2f2")
        self.tree.tag_configure("even", background="#ffffff")
        y = ttk.Scrollbar(lstf, orient="vertical", command=self.tree.yview); self.tree.configure(yscroll=y.set)
        self.tree.pack(side="left", fill="both", expand=True); y.pack(side="right", fill="y")
        pan.add(left, weight=2)

        # Right pane: MWO Backsearch (all IMTE CSVs)
        right = ttk.Frame(pan)
        srch = ttk.LabelFrame(right, text="MWO Backsearch (all months)", padding=6); srch.pack(fill="x")
        self.v_find_mwo = tk.StringVar(master=self)  # reuse for search
        ttk.Label(srch, text="Search").grid(row=0, column=0, sticky="w")
        e_mwo = ttk.Entry(srch, textvariable=self.v_find_mwo, width=18); e_mwo.grid(row=0, column=1, sticky="w", padx=(6,0))
        ttk.Button(srch, text="Find Assets", command=self._do_backsearch).grid(row=0, column=2, padx=(8,0))
        self.bs_status = ttk.Label(srch, text="", width=36); self.bs_status.grid(row=0, column=3, sticky="w", padx=(8,0))

        res = ttk.Frame(right); res.pack(fill="both", expand=True, pady=(6,0))
        self.bs_tree = ttk.Treeview(res, columns=("asset","first","last","uses","last_status"), show="headings", height=14, style="UltraUltra.Treeview")
        for c,w,txt in (("asset",138,"ASSET"),("first",90,"FIRST"),("last",90,"LAST"),("uses",54,"USES"),("last_status",86,"STATUS")):
            self.bs_tree.heading(c, text=txt); self.bs_tree.column(c, width=w, anchor="w")
        y2 = ttk.Scrollbar(res, orient="vertical", command=self.bs_tree.yview); self.bs_tree.configure(yscroll=y2.set)
        self.bs_tree.pack(side="left", fill="both", expand=True); y2.pack(side="right", fill="y")
        pan.add(right, weight=1)

        # Footer
        foot = ttk.Frame(self); foot.pack(fill="x", padx=8, pady=(0,8))
        self.net_lbl = ttk.Label(foot, text="Network: checking…"); self.net_lbl.pack(side="left")
        self.src_lbl = ttk.Label(foot, text=""); self.src_lbl.pack(side="left", padx=(12,0))
        ttk.Button(foot, text="Open Network Folder", command=self._open_share).pack(side="right", padx=(6,0))

        self.bind_all("<Return>", lambda e: self.save())
        self.bind_all("<Escape>", lambda e: self.reset())

        self._refresh_indicators()
        self._update_preview()
        self._refresh_list()

    # Helpers
    def _open_share(self):
        try:
            if os.path.isdir(SHARE_ROOT):
                if sys.platform.startswith("win"):
                    os.startfile(SHARE_ROOT)
                else:
                    subprocess.Popen(["xdg-open", SHARE_ROOT])
        except Exception: pass

    def _refresh_indicators(self):
        on = network_online()
        self.net_lbl.config(text=f"Network: {'ONLINE' if on else 'OFFLINE'}",
                            foreground=("green" if on else "red"))
        p = self.calmeta.get("path",""); src = self.calmeta.get("source","missing")
        short = p if len(p)<64 else ("..." + p[-61:])
        self.src_lbl.config(text=(f"Cal file: {src} • {short}" if p else "Cal file: NOT FOUND"))

    def _reload_cal(self):
        self.calmap, self.calmeta = load_cal_map()
        self._refresh_indicators(); self._update_preview()

    def _update_preview(self):
        key = (self.v_asset.get() or "").strip().upper()
        rec = self.calmap.get(key)
        if not rec:
            for lbl in (self.lbl_status,self.lbl_last,self.lbl_due,self.lbl_make,self.lbl_model,self.lbl_sn):
                try:
                    lbl.config(text=lbl.cget("text").split(':')[0] + ": —", foreground="black")
                except Exception:
                    pass
            return
        # Use equipment status for STATUS label; color the DUE date based on computed cal status
        cal_status = (rec.get("status") or "").upper()
        equip = rec.get("equip_status") or "—"
        color = {"OK": "green", "DUE SOON": "orange", "EXPIRED": "red"}.get(cal_status, "black")
        try:
            self.lbl_status.config(text=f"Status: {equip}", foreground="black")
            self.lbl_last.config(text=f"Last: {fmt_date(rec.get('last'))}")
            due_text = f"Due: {fmt_date(rec.get('due'))}"
            if "EXPIRE" in cal_status:
                due_text += " (EXPIRED)"
            self.lbl_due.config(text=due_text, foreground=color)
            self.lbl_make.config(text=f"Make: {rec.get('make','')}")
            self.lbl_model.config(text=f"Model: {rec.get('model','')}")
            self.lbl_sn.config(text=f"SN: {rec.get('sn','')}")
        except Exception:
            pass

    # IO
    def _paths(self):
        return month_paths()

    def _gen_entry_id(self):
        import random, csv, os
        seen = set()
        try:
            loc, net = self._paths()
            for path in (loc, net):
                if os.path.exists(path):
                    try:
                        with open(path, 'r', encoding='utf-8', newline='') as f:
                            rows = list(csv.reader(f))
                        if rows:
                            hdr = rows[0]
                            if 'entry_id' in hdr:
                                idx = hdr.index('entry_id')
                                for r in rows[1:]:
                                    if idx < len(r): seen.add(r[idx])
                    except Exception:
                        pass
        except Exception:
            pass
        for _ in range(1000):
            code = f"{random.randint(0,99999):05d}"
            if code not in seen:
                return code
        return code
    def _write_row(self, header, row):
        loc, net = self._paths()
        def _append(path):
            existed = os.path.exists(path)
            if existed:
                # Read actual header for migration
                try:
                    with open(path, "r", encoding="utf-8", newline="") as f:
                        import csv
                        rows = list(csv.reader(f))
                    actual_header = rows[0] if rows else header
                except Exception:
                    actual_header = header
            else:
                ensure_dir(path)
                actual_header = header
                with open(path, "a", encoding="utf-8", newline="") as f:
                    import csv
                    csv.writer(f).writerow(actual_header)
            # Align row to actual_header length
            # Map name->index for target header
            idx = {name.strip().lower(): i for i,name in enumerate(actual_header)}
            # Map source header name to value
            sidx = {name.strip().lower(): i for i,name in enumerate(header)}
            out = [""] * len(actual_header)
            for name, i in idx.items():
                if name in sidx and sidx[name] < len(row):
                    out[i] = row[sidx[name]]
            with open(path, "a", encoding="utf-8", newline="") as f:
                import csv
                csv.writer(f).writerow(out)
            # Try to sign
            try:
                from common.integrity import update_sig_for_csv
                update_sig_for_csv(path, actual_header, out)
            except Exception:
                pass
        _append(loc)
        try: _append(net)
        except Exception: pass

    def _refresh_list(self):
        self.tree.delete(*self.tree.get_children())
        loc, net = self._paths(); path = net if os.path.exists(net) else loc
        if not os.path.exists(path): return
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                rdr = csv.reader(f); rows = list(rdr)
            if not rows: return
            hdr, data = rows[0], rows[1:]
            def idx(c):
                try: return hdr.index(c)
                except ValueError: return -1
            ie = idx("entry_id"); its = idx("ts"); iu = idx("user"); im = idx("mwo"); ia = idx("asset"); ics = idx("cal_status")
            # newest first + zebra tags
            for i, r in enumerate(reversed(data[-400:])):
                ap = ""
                ia2 = idx("approved");
                icmt = idx("comments")
                if ia2!=-1 and ia2<len(r): ap = r[ia2]
                elif icmt!=-1 and icmt<len(r) and "OVERRIDE" in (r[icmt] or ""):
                    ap = "APPROVED"
                vals = [r[ie] if ie!=-1 and ie<len(r) else "",
                        r[its] if its!=-1 and its<len(r) else "",
                        r[iu] if iu!=-1 and iu<len(r) else "",
                        r[im] if im!=-1 and im<len(r) else "",
                        r[ia] if ia!=-1 and ia<len(r) else "",
                        r[ics] if ics!=-1 and ics<len(r) else "",
                        ap]
                tag = ("even" if i % 2 == 0 else "odd")
                self.tree.insert("", "end", values=vals, tags=(tag,))
        except Exception: pass

    # Backsearch
    def _do_backsearch(self):
        mwo = (self.v_find_mwo.get() or "").strip()
        q = mwo
        if not q:
            messagebox.showwarning("Backsearch", "Enter text to search (MWO / Asset / Entry ID).")
            return
        files = find_all_imte_csvs()
        found = {}
        for key, (path, source) in files.items():
            rows = read_rows(path)
            if not rows: continue
            hdr, data = rows[0], rows[1:]
            # map columns
            def idx(c):
                try: return hdr.index(c)
                except ValueError: return -1
            ie = idx("entry_id"); ie = idx("entry_id"); im = idx("mwo"); ia = idx("asset"); its = idx("ts"); ics = idx("cal_status")
            if im == -1 or ia == -1: continue
            for r in data:
                def hasq(v):
                    return (q.lower() in (v or '').lower())
                if (im!=-1 and im < len(r) and hasq(r[im])) or (ia!=-1 and ia < len(r) and hasq(r[ia])) or (ie!=-1 and ie < len(r) and hasq(r[ie])):
                    pass
                else:
                    continue
                asset = (r[ia] or '').strip()
                if not asset: continue
                ts = (r[its] if (its!=-1 and its < len(r)) else "")
                status = (r[ics] if (ics!=-1 and ics < len(r)) else "")
                ent = found.get(asset, {"first":"", "last":"", "uses":0, "last_status":""})
                if ts:
                    if not ent["first"] or ts < ent["first"]: ent["first"] = ts
                    if not ent["last"] or ts > ent["last"]: ent["last"] = ts
                ent["uses"] += 1
                if status: ent["last_status"] = status
                found[asset] = ent
        # populate tree
        self.bs_tree.delete(*self.bs_tree.get_children())
        for asset, ent in sorted(found.items(), key=lambda kv: kv[0].lower()):
            self.bs_tree.insert("", "end", values=(asset, ent["first"], ent["last"], ent["uses"], ent["last_status"]))
        self.bs_status.config(text=f"{len(found)} assets across {len(files)} months")

    # Actions
    def save(self):
        mwo = (self.v_mwo.get() or "").strip()
        asset = (self.v_asset.get() or "").strip()
        if not mwo or not asset:
            messagebox.showerror("IMTE Usage", f"MWO and IMTE Asset are required.\nGot mwo={mwo!r} asset={asset!r}")
            return
        comments = (self.v_comments.get() or "").strip()
        rec = self.calmap.get(asset.strip().upper(), {})
        # Approval gate (EXPIRED): use app-style verify_login
        status_val = (rec.get("status") or rec.get("cal_status") or "").strip().upper()
        if "EXPIRE" in status_val:
            approver_rec = self._approval_login_using_verify()
            if not approver_rec:
                return
            who = approver_rec.get("username","")
            ts_now = datetime.datetime.now().isoformat(timespec="seconds")
            comments = (comments + " | " if comments else "") + f"OVERRIDE: expired IMTE approved by {who} at {ts_now}"
            approved = "APPROVED"
            approved_by = who
            approved_name = approver_rec.get("full_name","")
            approved_ts = ts_now
        else:
            approved = ""
            approved_by = ""
            approved_name = ""
            approved_ts = ""

        row = [
            self._gen_entry_id(),
            datetime.datetime.now().isoformat(timespec="seconds"),
            self.session.username, self.session.role, self.session.workstation, APP_VERSION,
            mwo, asset, comments,
            rec.get("status",""),
            fmt_date(rec.get("last")),
            fmt_date(rec.get("due")),
            rec.get("make",""), rec.get("model",""), rec.get("sn",""),
            approved, approved_by, approved_name, approved_ts,
        ]
        header = ["entry_id","ts","user","role","workstation","app_version",
                  "mwo","asset","comments",
                  "cal_status","cal_last","cal_due","make","model","sn",
                  "approved","approved_by","approved_name","approved_ts"]
        try:
            self._write_row(header, row)
        except Exception as e:
            messagebox.showerror("Save failed", str(e)); return
        try:
            from common.audit import audit_log
            audit_log(APP_VERSION, self.session.username, "IMTE_USE", "IMTE", row[0], {
                "mwo": mwo, "asset": asset, "cal_status": rec.get("status",""),
                "approved": approved, "approved_by": approved_by, "approved_name": approved_name, "approved_ts": approved_ts
            })
        except Exception:
            pass
        messagebox.showinfo("Saved", f"Entry saved.")
        self.reset(); self._refresh_list()

    def reset(self):
        for v in (self.v_mwo, self.v_asset, self.v_comments): v.set("")
        self._update_preview()

    # --- Minimal trace helper (safe; no secrets) ---
    def _log_approval_debug(self, msg):
        try:
            import os, datetime
            ymd = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            logdir = os.path.join(SHARE_ROOT, "logs"); os.makedirs(logdir, exist_ok=True)
            with open(os.path.join(logdir, "imte_usage_trace.log"), "a", encoding="utf-8") as f:
                f.write(f"{ymd} | {msg}\n")
        except Exception:
            pass

    # --- Approval dialog that uses common.auth.verify_login (same as app.py) ---
    def _approval_login_using_verify(self):
        import tkinter as tk
        from tkinter import ttk

        class _Dlg(tk.Toplevel):
            def __init__(self, m):
                super().__init__(m)
                self.title("Approval Login"); self.resizable(False, False); self.result=None
                f = ttk.Frame(self, padding=10); f.pack(fill="both", expand=True)
                ttk.Label(f, text="Approver Username").grid(row=0, column=0, sticky="w")
                self.v_user = tk.StringVar()
                self.e_user = ttk.Entry(f, textvariable=self.v_user, width=34)
                self.e_user.grid(row=1, column=0, sticky="w")
                ttk.Label(f, text="PIN").grid(row=2, column=0, sticky="w", pady=(6,0))
                self.v_pin = tk.StringVar()
                self.e_pin = ttk.Entry(f, textvariable=self.v_pin, width=34, show="*")
                self.e_pin.grid(row=3, column=0, sticky="w")
                self.msg = tk.StringVar(value="")
                ttk.Label(f, textvariable=self.msg, foreground="red").grid(row=4, column=0, sticky="w", pady=(6,0))
                btns = ttk.Frame(f); btns.grid(row=5, column=0, sticky="e", pady=(8,0))
                ttk.Button(btns, text="Approve", command=self._ok).pack(side="left")
                ttk.Button(btns, text="Cancel", command=self._cancel).pack(side="left", padx=(6,0))
                # Key bindings
                self.bind("<Return>", lambda e: self._ok()); self.bind("<KP_Enter>", lambda e: self._ok()); self.bind("<Escape>", lambda e: self._cancel())
                self.after(50, self.e_pin.focus_set); self.transient(m); self.grab_set(); self.protocol("WM_DELETE_WINDOW", self._cancel)

            def _ok(self):
                try:
                    user = (self.v_user.get() or "").strip()
                    pin  = (self.v_pin.get()  or "").strip()
                    if not user:
                        self.msg.set("Enter username"); return
                    if not pin:
                        self.msg.set("Enter PIN"); return
                    try:
                        from common.auth import verify_login
                    except Exception as e:
                        self.msg.set("Auth unavailable"); return
                    ok, urec, msg = verify_login(user, pin)
                    if not ok:
                        self.msg.set(msg or "Login failed"); return
                    role = str(urec.get("role","")).lower()
                    if role not in ("admin","qa"):
                        self.msg.set("Approver must be admin or qa"); return
                    try: self.grab_release()
                    except Exception: pass
                    self.result = urec
                    self.destroy()
                except Exception as e:
                    self.msg.set(str(e))

            def _cancel(self):
                try: self.grab_release()
                except Exception: pass
                self.result = None; self.destroy()

        dlg = _Dlg(self); self.wait_window(dlg)
        if dlg.result:
            try: self._log_approval_debug(f"approve_ok user={dlg.result.get('username','')} role={dlg.result.get('role','')}")
            except Exception: pass
        else:
            try: self._log_approval_debug("approve_cancel_or_fail")
            except Exception: pass
        return dlg.result
