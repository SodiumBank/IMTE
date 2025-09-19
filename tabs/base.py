# tabs/base.py
# Shared base class for data-entry tabs with: header preview, form, table, footer buttons.
import os
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from config import SHARE_ROOT
try:
    from config import HEADER_ALIASES
except Exception:
    HEADER_ALIASES = {}

from common.csvio import month_csv_path, read_header_rows

class BaseLogTab(ttk.Frame):
    def __init__(self, master, title, prefix, headers, fields, show_cols=None):
        super().__init__(master)
        self.title = title
        self.prefix = prefix
        self.headers = headers
        self.fields = fields
        self.show_cols = show_cols or headers
        self.vars = {}
        self._controls = {}
        self.status_enabled = getattr(self, "status_enabled", False)
        self.first_entry = None
        self._build_ui()

    # ---------- UI ----------
    def _build_ui(self):
        # Header: calibration preview on the right
        self.header_bar = ttk.Frame(self, padding=(10, 6))
        self.header_bar.pack(fill="x")

        self.preview = ttk.Frame(self.header_bar)
        self.preview.pack(side="right")
        self._preview_vars = {k: tk.StringVar(value="") for k in ("status","last","due","make","model","sn","cert_path")}
        self._preview_widgets = {}

        def _row(lbl, key):
            r = ttk.Frame(self.preview); r.pack(anchor="e", pady=0)
            ttk.Label(r, text=lbl).pack(side="left")
            lab = ttk.Label(r, textvariable=self._preview_vars[key])
            lab.pack(side="left")
            self._preview_widgets[key] = lab

        for lbl, key in [("Status: ", "status"), ("Last: ", "last"), ("Due: ", "due"),
                         ("Make: ", "make"), ("Model: ", "model"), ("SN: ", "sn")]:
            _row(lbl, key)

        btnr = ttk.Frame(self.preview); btnr.pack(anchor="e")
        ttk.Button(btnr, text="Open Cert", command=self._open_cert_from_preview).pack(side="left", padx=(6, 0))

        # Form below header
        form = ttk.Frame(self, padding=(10, 6))
        form.pack(fill="x")

        for i, item in enumerate(self.fields):
            # Unpack with safety in case tuple length varies
            label, name, width, kind = item[0], item[1], item[2], item[3]
            extras = item[4:] if len(item) > 4 else []
            ttk.Label(form, text=label).grid(row=0, column=i, sticky="w")

            if kind == "entry":
                v = tk.StringVar()
                ent = ttk.Entry(form, textvariable=v, width=width, font=("Segoe UI", 12))
                ent.grid(row=1, column=i, sticky="we", padx=6)
                if self.first_entry is None:
                    self.first_entry = ent
                self.vars[name] = v
                self._controls[name] = ent

            elif kind == "combo":
                v = tk.StringVar()
                values = extras[0] if extras else []
                cb = ttk.Combobox(form, values=values, textvariable=v, state="readonly", width=width, font=("Segoe UI", 12))
                cb.grid(row=1, column=i, sticky="we", padx=6)
                if self.first_entry is None:
                    self.first_entry = cb
                self.vars[name] = v
                self._controls[name] = cb

            elif kind == "spin2":
                # extras[0] is a tuple of (hh_name, mm_name)
                hh_name, mm_name = extras[0] if extras else (f"{name}_hh", f"{name}_mm")
                hh = tk.StringVar(value="08")
                mm = tk.StringVar(value="00")
                box = ttk.Frame(form); box.grid(row=1, column=i, sticky="w", padx=6)
                sh = ttk.Spinbox(box, from_=0, to=23, wrap=True, textvariable=hh, width=3, format="%02.0f", font=("Segoe UI", 12))
                sm = ttk.Spinbox(box, from_=0, to=59, wrap=True, textvariable=mm, width=3, format="%02.0f", font=("Segoe UI", 12))
                sh.pack(side="left"); ttk.Label(box, text=":").pack(side="left"); sm.pack(side="left")
                self.vars[hh_name] = hh; self.vars[mm_name] = mm
                self._controls[hh_name] = sh; self._controls[mm_name] = sm

            elif kind == "date":
                v = tk.StringVar()
                ent = ttk.Entry(form, textvariable=v, width=width, font=("Segoe UI", 12))
                ent.grid(row=1, column=i, sticky="we", padx=6)
                if self.first_entry is None:
                    self.first_entry = ent
                self.vars[name] = v
                self._controls[name] = ent

            elif kind == "userbadge":
                # Shown in the app chrome, not in the form inputs
                pass

        # Table
        wrap = ttk.Frame(self, padding=(10, 6))
        wrap.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(wrap, columns=self.show_cols, show="headings", height=14)
        for c in self.show_cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=max(90, int(1100 / max(1, len(self.show_cols)))), anchor="w")
        y = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        x = ttk.Scrollbar(wrap, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscroll=y.set, xscroll=x.set)
        self.tree.pack(side="left", fill="both", expand=True)
        y.pack(side="right", fill="y")
        x.pack(side="bottom", fill="x")

        # Status row color tags
        try:
            self.tree.tag_configure("status_pending", foreground="red")
            self.tree.tag_configure("status_approved", foreground="green")
        except Exception:
            pass

        # Footer buttons
        self.footer_bar = ttk.Frame(self, padding=(10, 6))
        self.action_bar = self.footer_bar # backward-compat for older tabs
        self.footer_bar.pack(fill="x")
        ttk.Button(self.footer_bar, text="Save (Enter)", command=self.save).pack(side="left")
        ttk.Button(self.footer_bar, text="Reset (Esc)", command=self.reset).pack(side="left", padx=(6, 0))
        ttk.Button(self.footer_bar, text="Open Network Folder", command=self.open_share).pack(side="right")

        # Status label
        self.status = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.status, anchor="w", padding=(10, 4)).pack(fill="x")

        # Key bindings
        self.bind_all("<Return>", lambda e: self.save())
        self.bind_all("<Escape>", lambda e: self.reset())

        if self.first_entry is not None:
            self.first_entry.focus_set()

    # ---------- Helpers ----------
    def _paths(self):
        # returns (network_csv_path, share_root)
        return month_csv_path(SHARE_ROOT, self.prefix), SHARE_ROOT

    def open_share(self):
        try:
            webbrowser.open(self._paths()[1])
        except Exception as e:
            messagebox.showerror("Open Network Folder", str(e))

    def set_status(self, text, tag="ok"):
        self.status.set(text)

    def _read_current(self):
        p, _ = self._paths()
        hdr, rows = read_header_rows(p)
        return p, hdr, rows

    def _col_index_with_alias(self, idx, key):
        """Find a column by primary key or any alias."""
        if key in idx:
            return idx[key]
        for alt in HEADER_ALIASES.get(key, []):
            if alt in idx:
                return idx[alt]
        return None

    def refresh_list(self):
        try:
            path, hdr, rows = self._read_current()
            idx = {(h or "").strip(): i for i, h in enumerate(hdr)}
            data = []
            for r in rows[-200:]:
                rec = {(h or "").strip(): (r[i] if i < len(r) else "") for h, i in idx.items()}
                data.append(rec)

            def parse_ts(s):
                try:
                    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
                except Exception:
                    return datetime.min

            for rec in data:
                rec["_ts"] = parse_ts(rec.get("ts_local", ""))
                if getattr(self, "status_enabled", False) and hasattr(self, "_compute_status"):
                    rec["_status"] = self._compute_status(rec)
                else:
                    rec["_status"] = None

            if getattr(self, "status_enabled", False):
                data.sort(key=lambda d: (0 if d.get("_status", "Pending") == "Pending" else 1,
                                         -d["_ts"].timestamp()))
            else:
                data.sort(key=lambda d: -d["_ts"].timestamp())

            self.tree.delete(*self.tree.get_children())
            for rec in data:
                display = []
                for key in self.show_cols:
                    if key == "Status":
                        display.append(rec.get("_status") or "")
                        continue
                    src = "work_order" if key == "MWO" else key
                    val = rec.get(src, "")
                    if key == "ts_local" and val:
                        try:
                            dt = datetime.strptime(val, "%Y-%m-%d %H:%M:%S")
                            val = dt.strftime("%I:%M %p").lstrip("0")
                        except Exception:
                            pass
                    display.append(val)

                tags = ()
                if getattr(self, "status_enabled", False):
                    tags = ("status_approved",) if rec.get("_status") == "Approved" else ("status_pending",)
                self.tree.insert("", "end", values=display, tags=tags)
        except Exception:
            # Silent refresh failure; UI should stay responsive
            pass

    def reset(self):
        for v in self.vars.values():
            try:
                v.set("")
            except Exception:
                pass
        self.refresh_list()
        if self.first_entry is not None:
            self.first_entry.focus_set()

    # ---------- Calibration preview helpers ----------
    def set_cal_preview(self, rec: dict):
        """Set the calibration preview labels. 'rec' may include: status,last,due,make,model,sn,cert_path"""
        rec = rec or {}
        try:
            s = rec.get("status", "") or ""
            self._preview_vars["status"].set(s)
            self._preview_vars["last"].set(rec.get("last", "") or "")
            self._preview_vars["due"].set(rec.get("due", "") or "")
            self._preview_vars["make"].set(rec.get("make", "") or "")
            self._preview_vars["model"].set(rec.get("model", "") or "")
            self._preview_vars["sn"].set(rec.get("sn", "") or "")
            self._preview_vars["cert_path"].set(rec.get("cert_path", "") or "")
            # Color hint on status
            color = ""
            su = s.upper()
            if su == "OK":
                color = "green"
            elif "SOON" in su:
                color = "orange"
            elif su == "EXPIRED":
                color = "red"
            if color:
                try:
                    self._preview_widgets["status"].configure(foreground=color)
                except Exception:
                    pass
        except Exception:
            pass

    def clear_cal_preview(self):
        self.set_cal_preview({"status": "", "last": "", "due": "", "make": "", "model": "", "sn": "", "cert_path": ""})

    def _open_cert_from_preview(self):
        p = self._preview_vars.get("cert_path").get() if self._preview_vars.get("cert_path") else ""
        if not p:
            return
        try:
            if os.path.exists(p):
                os.startfile(p)
            else:
                webbrowser.open(p)
        except Exception:
            pass
