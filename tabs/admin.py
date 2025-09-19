# tabs/admin.py — Popup dialogs + RBAC (admin-only user changes; admin+QA cert changes)
import re, calendar
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from .base import BaseLogTab
from common.auth import load_users, upsert_user, load_certs, upsert_cert, delete_cert
from common.certs import all_codes, name_for

USERNAME_RX = re.compile(r"[^a-z]")

def make_username(first: str, last: str) -> str:
    f = USERNAME_RX.sub("", (first or "").strip().lower())
    l = USERNAME_RX.sub("", (last or "").strip().lower())
    if f and l: return f + "." + l
    return f or l

# -------- Simple Calendar Dialog --------
class CalendarDialog(tk.Toplevel):
    def __init__(self, master, initial: str = ""):
        super().__init__(master)
        self.title("Select date"); self.resizable(False, False)
        self.result = None
        today = date.today()
        try:
            if initial:
                y, m, d = [int(x) for x in initial.split("-")]
                cur = date(y, m, d)
            else:
                cur = today
        except Exception:
            cur = today
        self.year = tk.IntVar(value=cur.year)
        self.month = tk.IntVar(value=cur.month)
        self._build()
        self._render()

        self.grab_set()
        self.transient(master)
        self.wait_visibility(); self.focus_force()

    def _build(self):
        nav = ttk.Frame(self, padding=6); nav.pack(fill="x")
        ttk.Button(nav, text="<", width=3, command=self._prev).pack(side="left")
        ttk.Label(nav, text=" " * 2).pack(side="left")
        self.lbl = ttk.Label(nav, text=""); self.lbl.pack(side="left")
        ttk.Button(nav, text=">", width=3, command=self._next).pack(side="right")

        self.gridf = ttk.Frame(self, padding=6); self.gridf.pack()

        btns = ttk.Frame(self, padding=6); btns.pack(fill="x")
        ttk.Button(btns, text="Clear", command=self._clear).pack(side="left")
        ttk.Button(btns, text="Cancel", command=self._cancel).pack(side="right")
    
    def _render(self):
        for w in self.gridf.winfo_children():
            w.destroy()
        y = self.year.get(); m = self.month.get()
        import calendar as _cal
        self.lbl.config(text=f"{_cal.month_name[m]} {y}")
        for i, wd in enumerate(["Mo","Tu","We","Th","Fr","Sa","Su"]):
            ttk.Label(self.gridf, text=wd, width=3).grid(row=0, column=i)
        cal = _cal.Calendar(firstweekday=0).monthdayscalendar(y, m)
        for r, week in enumerate(cal, start=1):
            for c, d in enumerate(week):
                if d == 0:
                    ttk.Label(self.gridf, text="").grid(row=r, column=c)
                else:
                    b = ttk.Button(self.gridf, text=str(d), width=3, command=lambda dd=d: self._choose(dd))
                    b.grid(row=r, column=c, padx=1, pady=1)

    def _prev(self):
        m = self.month.get() - 1; y = self.year.get()
        if m < 1: m = 12; y -= 1
        self.month.set(m); self.year.set(y); self._render()
    def _next(self):
        m = self.month.get() + 1; y = self.year.get()
        if m > 12: m = 1; y += 1
        self.month.set(m); self.year.set(y); self._render()
    def _choose(self, d):
        self.result = f"{self.year.get():04d}-{self.month.get():02d}-{d:02d}"
        self.destroy()
    def _clear(self): self.result = ""; self.destroy()
    def _cancel(self): self.result = None; self.destroy()

def pick_date(master, initial=""):
    dlg = CalendarDialog(master, initial)
    master.wait_window(dlg)
    return dlg.result

# -------- Popup Dialogs --------
class CertDialog(tk.Toplevel):
    def __init__(self, master, username: str, existing: dict = None):
        super().__init__(master); self.title(("Edit Cert" if existing else "Add Cert")); self.resizable(False, False)
        self.username = username; self.result = None
        v_code = tk.StringVar(value=(existing.get("cert_code") if existing else (all_codes()[0] if all_codes() else "")))
        v_name = tk.StringVar(value=(existing.get("cert_name") if existing else name_for(v_code.get())))
        v_issued = tk.StringVar(value=(existing.get("issued","") if existing else ""))
        v_expires = tk.StringVar(value=(existing.get("expires","") if existing else ""))
        v_insp = tk.BooleanVar(value=(str(existing.get("inspector_enabled","")).lower() in ("1","true","yes","y") if existing else False))

        frm = ttk.Frame(self, padding=10); frm.pack(fill="both", expand=True)
        ttk.Label(frm, text="Cert").grid(row=0, column=0, sticky="w")
        cb = ttk.Combobox(frm, values=all_codes(), textvariable=v_code, state=("readonly" if existing else "readonly"), width=18)
        cb.grid(row=1, column=0, sticky="w")
        def on_code(*_): v_name.set(name_for(v_code.get()))
        cb.bind("<<ComboboxSelected>>", on_code)

        ttk.Label(frm, text="Name").grid(row=0, column=1, sticky="w", padx=(8,0))
        ttk.Entry(frm, textvariable=v_name, state="readonly", width=28).grid(row=1, column=1, sticky="w", padx=(8,0))

        ttk.Label(frm, text="Issue Date").grid(row=2, column=0, sticky="w", pady=(8,0))
        row2 = ttk.Frame(frm); row2.grid(row=3, column=0, sticky="w")
        ttk.Entry(row2, textvariable=v_issued, width=16).pack(side="left")
        ttk.Button(row2, text="📅", width=3, command=lambda: v_issued.set(pick_date(self, v_issued.get()) or v_issued.get())).pack(side="left", padx=(4,0))

        ttk.Label(frm, text="Expiration Date").grid(row=2, column=1, sticky="w", pady=(8,0), padx=(8,0))
        row3 = ttk.Frame(frm); row3.grid(row=3, column=1, sticky="w", padx=(8,0))
        ttk.Entry(row3, textvariable=v_expires, width=16).pack(side="left")
        ttk.Button(row3, text="📅", width=3, command=lambda: v_expires.set(pick_date(self, v_expires.get()) or v_expires.get())).pack(side="left", padx=(4,0))

        ttk.Checkbutton(frm, text="Inspector", variable=v_insp).grid(row=4, column=0, sticky="w", pady=(10,0))

        btns = ttk.Frame(frm); btns.grid(row=5, column=0, columnspan=2, sticky="e", pady=(10,0))
        ttk.Button(btns, text="Cancel", command=self.destroy).pack(side="right")
        def _ok():
            self.result = {
                "username": self.username,
                "cert_code": v_code.get().strip(),
                "cert_name": name_for(v_code.get().strip()),
                "issued": v_issued.get().strip(),
                "expires": v_expires.get().strip(),
                "inspector_enabled": bool(v_insp.get()),
            }
            self.destroy()
        ttk.Button(btns, text="Save", command=_ok).pack(side="right", padx=(8,0))

        self.grab_set(); self.transient(master); self.wait_visibility(); self.focus_force()

class UserDialog(tk.Toplevel):
    def __init__(self, master, existing: dict = None):
        super().__init__(master); self.title(("Edit User" if existing else "Add User")); self.resizable(False, False)
        self.result = None
        v_first = tk.StringVar(value=""); v_last = tk.StringVar(value="")
        full = existing.get("full_name","") if existing else ""
        if full:
            parts = full.split(); v_first.set(parts[0]); v_last.set(" ".join(parts[1:]))
        v_username = tk.StringVar(value=(existing.get("username") if existing else ""))
        v_full = tk.StringVar(value=(existing.get("full_name") if existing else ""))
        v_role = tk.StringVar(value=(existing.get("role") if existing else "tech"))
        v_active = tk.BooleanVar(value=(existing.get("is_active", True) if existing else True))
        v_pin = tk.StringVar(value="")

        def recompute(*_):
            if not existing:
                v_username.set(make_username(v_first.get(), v_last.get()))
                v_full.set(((v_first.get() or "").strip() + " " + (v_last.get() or "").strip()).strip())

        frm = ttk.Frame(self, padding=10); frm.pack(fill="both", expand=True)
        ttk.Label(frm, text="First").grid(row=0, column=0, sticky="w")
        e1 = ttk.Entry(frm, textvariable=v_first, width=16); e1.grid(row=1, column=0, sticky="w"); e1.bind("<KeyRelease>", recompute)
        ttk.Label(frm, text="Last").grid(row=0, column=1, sticky="w", padx=(8,0))
        e2 = ttk.Entry(frm, textvariable=v_last, width=16); e2.grid(row=1, column=1, sticky="w", padx=(8,0)); e2.bind("<KeyRelease>", recompute)

        ttk.Label(frm, text="Username").grid(row=0, column=2, sticky="w", padx=(8,0))
        ttk.Entry(frm, textvariable=v_username, width=20, state=("readonly" if existing else "readonly")).grid(row=1, column=2, sticky="w", padx=(8,0))

        ttk.Label(frm, text="Full Name").grid(row=0, column=3, sticky="w", padx=(8,0))
        ttk.Entry(frm, textvariable=v_full, width=24).grid(row=1, column=3, sticky="w", padx=(8,0))

        ttk.Label(frm, text="Role").grid(row=0, column=4, sticky="w", padx=(8,0))
        ttk.Combobox(frm, values=["admin","QA","tech"], textvariable=v_role, state="readonly", width=12).grid(row=1, column=4, sticky="w", padx=(8,0))
        ttk.Checkbutton(frm, text="Active", variable=v_active).grid(row=1, column=5, sticky="w", padx=(12,0))

        ttk.Label(frm, text="Set/Reset PIN").grid(row=2, column=0, sticky="w", pady=(10,0))
        ttk.Entry(frm, textvariable=v_pin, width=20, show="*").grid(row=3, column=0, sticky="w")

        btns = ttk.Frame(frm); btns.grid(row=4, column=0, columnspan=6, sticky="e", pady=(10,0))
        ttk.Button(btns, text="Cancel", command=self.destroy).pack(side="right")
        def _ok():
            self.result = {
                "username": v_username.get().strip(),
                "full_name": v_full.get().strip(),
                "role": v_role.get().strip() or "tech",
                "is_active": bool(v_active.get()),
                "pin": v_pin.get().strip() or None,
            }
            self.destroy()
        ttk.Button(btns, text="Save", command=_ok).pack(side="right", padx=(8,0))

        self.grab_set(); self.transient(master); self.wait_visibility(); self.focus_force()

class AdminTab(BaseLogTab):
    def save(self): pass  # not used
    def reset(self): pass

    def __init__(self, master, session):
        self.session = session
        self.perms = {
            "edit_users": (self.session.role == "admin"),
            "edit_certs": (self.session.role in ("admin","QA")),
            "remove_certs": (self.session.role == "admin"),
        }
        # Use base for look but then clear its widgets
        fields = [("","user",22,"userbadge")]
        super().__init__(master, "Users & Certs", "ADMIN", ["col"], fields, ["col"])
        for w in list(self.winfo_children()):
            try: w.destroy()
            except Exception: pass
        self._build_admin_ui()

    def _build_admin_ui(self):
        paned = ttk.Panedwindow(self, orient="horizontal"); paned.pack(fill="both", expand=True)

        # Left: Certs list
        left = ttk.Frame(paned, padding=10); paned.add(left, weight=1)
        hL = ttk.Frame(left); hL.pack(fill="x")
        ttk.Label(hL, text="Certs").pack(side="left")
        self.lbl_for_user = ttk.Label(hL, text="(select a user)", foreground="gray"); self.lbl_for_user.pack(side="right")

        # Cert toolbar
        tL = ttk.Frame(left); tL.pack(fill="x", pady=(6,4))
        self.btn_add_cert = ttk.Button(tL, text="Add Cert", command=self._add_cert_popup)
        self.btn_add_cert.pack(side="left")
        self.btn_edit_cert = ttk.Button(tL, text="Edit Cert", command=self._edit_cert_popup)
        self.btn_edit_cert.pack(side="left", padx=(6,0))
        self.btn_remove_cert = ttk.Button(tL, text="Remove Cert", command=self._remove_cert)
        self.btn_remove_cert.pack(side="right")

        self.cert_tree = ttk.Treeview(left, columns=("cert_code","cert_name","issued","expires","inspector_enabled"),
                                      show="headings", height=20)
        for c, w in (("cert_code",120),("cert_name",240),("issued",120),("expires",120),("inspector_enabled",120)):
            self.cert_tree.heading(c, text=c.replace("_"," ").title())
            self.cert_tree.column(c, width=w, anchor="w")
        y = ttk.Scrollbar(left, orient="vertical", command=self.cert_tree.yview)
        self.cert_tree.configure(yscroll=y.set)
        self.cert_tree.pack(side="left", fill="both", expand=True)
        y.pack(side="right", fill="y")

        # Right: Users list
        right = ttk.Frame(paned, padding=10); paned.add(right, weight=1)
        hR = ttk.Frame(right); hR.pack(fill="x")
        ttk.Label(hR, text="Users").pack(side="left")
        tR = ttk.Frame(right); tR.pack(fill="x", pady=(6,4))
        self.btn_add_user = ttk.Button(tR, text="Add User", command=self._add_user_popup)
        self.btn_add_user.pack(side="left")
        self.btn_edit_user = ttk.Button(tR, text="Edit User", command=self._edit_user_popup)
        self.btn_edit_user.pack(side="left", padx=(6,0))

        self.user_tree = ttk.Treeview(right, columns=("username","full_name","role","active"), show="headings", height=20)
        for c, w in (("username",180),("full_name",240),("role",100),("active",80)):
            self.user_tree.heading(c, text=c.replace("_"," ").title())
            self.user_tree.column(c, width=w, anchor="w")
        y2 = ttk.Scrollbar(right, orient="vertical", command=self.user_tree.yview)
        self.user_tree.configure(yscroll=y2.set)
        self.user_tree.pack(side="left", fill="both", expand=True)
        y2.pack(side="right", fill="y")
        self.user_tree.bind("<<TreeviewSelect>>", lambda e: self._on_select_user())

        # Apply RBAC: disable/enable buttons based on role
        if not self.perms["edit_users"]:
            self.btn_add_user.state(["disabled"])
            self.btn_edit_user.state(["disabled"])
        if not self.perms["edit_certs"]:
            self.btn_add_cert.state(["disabled"])
            self.btn_edit_cert.state(["disabled"])
        if not self.perms["remove_certs"]:
            self.btn_remove_cert.state(["disabled"])

        self._refresh_users()

    # ----- data ops -----
    def _refresh_users(self):
        self.user_tree.delete(*self.user_tree.get_children())
        users = load_users()
        for key in sorted(users.keys()):
            u = users[key]
            self.user_tree.insert("", "end", iid=u["username"], values=(u["username"], u.get("full_name",""), u.get("role","tech"), "Yes" if u.get("is_active",True) else "No"))

    def _on_select_user(self):
        sel = self.user_tree.selection()
        uname = sel[0] if sel else None
        self._refresh_certs(uname)

    def _refresh_certs(self, uname):
        self.cert_tree.delete(*self.cert_tree.get_children())
        if not uname:
            self.lbl_for_user.config(text="(select a user)")
            return
        self.lbl_for_user.config(text=f"for: {uname}")
        for rec in load_certs(uname):
            self.cert_tree.insert("", "end", iid=rec.get("cert_code",""), values=(
                rec.get("cert_code",""), rec.get("cert_name",""), rec.get("issued",""), rec.get("expires",""),
                "Yes" if str(rec.get("inspector_enabled","")).lower() in ("1","true","yes","y") else "No"
            ))

    # ----- popups (with RBAC enforcement) -----
    def _add_user_popup(self):
        if not self.perms["edit_users"]:
            messagebox.showerror("Permission", "Only admin can add or edit users.")
            return
        from tkinter import simpledialog  # ensure toolkit loaded
        dlg = UserDialog(self)
        self.wait_window(dlg)
        if not dlg.result: return
        r = dlg.result
        if not r["username"]:
            messagebox.showerror("Add User", "First/Last required to generate username."); return
        upsert_user(r["username"], r["full_name"], r["role"], pin=r["pin"], is_active=r["is_active"])
        self._refresh_users()

    def _edit_user_popup(self):
        if not self.perms["edit_users"]:
            messagebox.showerror("Permission", "Only admin can add or edit users.")
            return
        sel = self.user_tree.selection()
        if not sel: 
            messagebox.showerror("Edit User", "Select a user first."); return
        uname = sel[0]
        users = load_users(); u = users.get(uname.lower())
        dlg = UserDialog(self, existing=u or {"username": uname})
        self.wait_window(dlg)
        if not dlg.result: return
        r = dlg.result
        upsert_user(uname, r["full_name"], r["role"], pin=r["pin"], is_active=r["is_active"])
        self._refresh_users()
        try: self.user_tree.selection_set(uname)
        except Exception: pass

    def _add_cert_popup(self):
        if not self.perms["edit_certs"]:
            messagebox.showerror("Permission", "Only admin or QA can add/edit certs.")
            return
        sel = self.user_tree.selection()
        if not sel: 
            messagebox.showerror("Add Cert", "Select a user first."); return
        uname = sel[0]
        dlg = CertDialog(self, uname)
        self.wait_window(dlg)
        if not dlg.result: return
        rec = dlg.result
        upsert_cert(uname, rec["cert_code"], rec["cert_name"], rec["issued"], rec["expires"], rec["inspector_enabled"])
        self._refresh_certs(uname)

    def _edit_cert_popup(self):
        if not self.perms["edit_certs"]:
            messagebox.showerror("Permission", "Only admin or QA can add/edit certs.")
            return
        sel = self.user_tree.selection()
        if not sel: 
            messagebox.showerror("Edit Cert", "Select a user first."); return
        uname = sel[0]
        selc = self.cert_tree.selection()
        if not selc:
            messagebox.showerror("Edit Cert", "Select a cert first."); return
        code = self.cert_tree.item(selc[0], "values")[0]
        # Find existing
        existing = None
        for rec in load_certs(uname):
            if rec.get("cert_code","") == code:
                existing = rec; break
        dlg = CertDialog(self, uname, existing=existing or {"cert_code": code})
        self.wait_window(dlg)
        if not dlg.result: return
        rec = dlg.result
        upsert_cert(uname, rec["cert_code"], rec["cert_name"], rec["issued"], rec["expires"], rec["inspector_enabled"])
        self._refresh_certs(uname)

    def _remove_cert(self):
        if not self.perms["remove_certs"]:
            messagebox.showerror("Permission", "Only admin can remove certs.")
            return
        selu = self.user_tree.selection()
        selc = self.cert_tree.selection()
        if not selu or not selc: return
        uname = selu[0]
        code = self.cert_tree.item(selc[0], "values")[0]
        if not tk.messagebox.askyesno("Remove Cert", f"Remove {code} from {uname}?"): return
        delete_cert(uname, code)
        self._refresh_certs(uname)
