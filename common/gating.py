# common/gating.py — v0.9.2 compliance helpers
import os, csv
from datetime import datetime, date
from typing import List, Dict, Tuple

# Expect these in config.py; fall back to defaults if missing
try:
    from config import USERS_CSV, USERCERTS_CSV
except Exception:
    USERS_CSV = "users.csv"
    USERCERTS_CSV = "user_certs.csv"

# Tab requirements (can be overridden by config.TAB_REQUIREMENTS / INSPECTOR_CERTS)
DEFAULT_TAB_REQUIREMENTS = {
    "CLEAN": ["ESD", "NASA-STD-8739.1/6"],
    "POLY":  ["ESD", "NASA-STD-8739.1/6"],
    "TENS":  ["ESD", "IPC/WHMA-A-620"],
    "BAKE":  ["ESD"],
    "IMTE":  [],
}
DEFAULT_INSPECTOR_CERTS = {
    "CLEAN": ["NASA-STD-8739.1/6", "IPC/WHMA-A-620", "ESD"],
    "POLY":  ["NASA-STD-8739.1/6", "ESD"],
    "TENS":  ["IPC/WHMA-A-620", "ESD"],
    "BAKE":  ["ESD"],
}

try:
    from config import TAB_REQUIREMENTS
except Exception:
    TAB_REQUIREMENTS = DEFAULT_TAB_REQUIREMENTS
try:
    from config import INSPECTOR_CERTS
except Exception:
    INSPECTOR_CERTS = DEFAULT_INSPECTOR_CERTS

def _read_usercerts() -> Dict[str, Dict[str, Dict[str,str]]]:
    """Return dict: username -> cert_code -> {expires, inspector, active, cert_name?}"""
    out: Dict[str, Dict[str, Dict[str,str]]] = {}
    if not os.path.exists(USERCERTS_CSV):
        return out
    with open(USERCERTS_CSV, "r", encoding="utf-8", newline="") as f:
        rdr = csv.reader(f)
        rows = list(rdr)
        if not rows:
            return out
        hdr = rows[0]
        idx = {h:i for i,h in enumerate(hdr)}
        for r in rows[1:]:
            u = (r[idx.get("username",-1)] if idx.get("username",-1) != -1 and idx["username"] < len(r) else "").strip()
            if not u: 
                continue
            code = (r[idx.get("cert_code",-1)] if idx.get("cert_code",-1) != -1 and idx["cert_code"] < len(r) else "").strip()
            if not code: 
                continue
            rec = {
                "cert_name": (r[idx.get("cert_name",-1)] if idx.get("cert_name",-1) != -1 and idx["cert_name"] < len(r) else ""),
                "expires": (r[idx.get("expires",-1)] if idx.get("expires",-1) != -1 and idx["expires"] < len(r) else ""),
                "inspector": ((r[idx.get("inspector",-1)] if idx.get("inspector",-1) != -1 and idx["inspector"] < len(r) else "NO").upper()=="YES"),
                "active": ((r[idx.get("active",-1)] if idx.get("active",-1) != -1 and idx["active"] < len(r) else "YES").upper()=="YES"),
            }
            out.setdefault(u, {})[code] = rec
    return out

def _parse_date(s: str):
    s = (s or "").strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except Exception:
            pass
    return None

def _is_cert_valid(rec: Dict[str,str], today: date=None) -> bool:
    today = today or date.today()
    if not rec or not rec.get("active", True):
        return False
    exp = _parse_date(rec.get("expires",""))
    if exp and exp < today:
        return False
    return True

def user_has_required_certs(tab_code: str, username: str, today: date=None) -> bool:
    ucerts = _read_usercerts().get(username, {})
    need = TAB_REQUIREMENTS.get(tab_code, [])
    if not need: 
        return True
    for code in need:
        rec = ucerts.get(code)
        if not _is_cert_valid(rec, today=today):
            return False
    return True

def user_is_inspector_for(tab_code: str, username: str, today: date=None) -> bool:
    ucerts = _read_usercerts().get(username, {})
    allow = INSPECTOR_CERTS.get(tab_code, [])
    for code in allow:
        rec = ucerts.get(code)
        if rec and rec.get("inspector", False) and _is_cert_valid(rec, today=today):
            return True
    return False

def user_can_approve(tab_code: str, username: str) -> bool:
    """Compatibility function used by tabs. True only if user is valid inspector for the tab."""
    return user_is_inspector_for(tab_code, username)

# --- PIN re-auth prompt for approvals ---
def prompt_reauth(master, session) -> bool:
    """Ask for current user's PIN again before sensitive actions. Returns True if ok."""
    import tkinter as tk
    from tkinter import ttk, simpledialog, messagebox
    try:
        from common.auth import verify_login
    except Exception:
        return True  # if auth missing, do not block

    class _Dlg(tk.Toplevel):
        def __init__(self, m):
            super().__init__(m); self.title("Re-authenticate"); self.resizable(False, False); self.result=None
            f = ttk.Frame(self, padding=10); f.pack(fill="both", expand=True)
            ttk.Label(f, text=f"User: {session.username}").grid(row=0, column=0, sticky="w")
            ttk.Label(f, text="Re-enter PIN").grid(row=1, column=0, sticky="w", pady=(6,0))
            self.pin = tk.StringVar(value="")
            ttk.Entry(f, textvariable=self.pin, show="*", width=26).grid(row=2, column=0, sticky="w")
            box = ttk.Frame(f); box.grid(row=3, column=0, sticky="e", pady=(10,0))
            ttk.Button(box, text="Cancel", command=self._cancel).pack(side="right")
            ttk.Button(box, text="OK", command=self._ok).pack(side="right", padx=(8,0))
            self.bind("<Return>", lambda e: self._ok()); self.grab_set(); self.after(50, self.lift)
        def _ok(self):
            ok, _, _ = verify_login(session.username, self.pin.get().strip())
            if not ok:
                messagebox.showerror("Re-authenticate", "Incorrect PIN."); return
            self.result=True; self.destroy()
        def _cancel(self):
            self.result=False; self.destroy()

    dlg = _Dlg(master); master.wait_window(dlg)
    return bool(dlg.result)
