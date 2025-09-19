# app.py — Login front/center fix (forced topmost + periodic lift)
import tkinter as tk
from tkinter import ttk, messagebox
import platform, datetime, sys, traceback

# --- Safe imports (version/resync optional) ---
try:
    from common.version import APP_VERSION
except Exception:
    APP_VERSION = "0.9.2-pre"

from common.auth import verify_login, ensure_bootstrap_admin
import tabs.imte_usage_shim  # ensures IMTEUsageTab has refresh methods

try:
    from common.resync import resync_month
    HAS_RESYNC = True
except Exception:
    HAS_RESYNC = False
    def resync_month(yyyy, mm): return []

from tabs.imte_usage import IMTEUsageTab
from tabs.bakeouts import BakeoutsTab
from tabs.cleanliness import CleanlinessTab
from tabs.polymerics import PolymericsTab
from tabs.tensile import TensileTab

LOG = "startup_error.log"
def log(msg):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass

class Session:
    def __init__(self, user):
        self.username = user["username"]
        self.full_name = user.get("full_name","")
        self.role = user.get("role","tech")
        self.workstation = platform.node()
        self.app_version = APP_VERSION

class LoginDialog(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Voyager IMTE Logger — Login")
        self.resizable(False, False)
        self.result = None

        frm = ttk.Frame(self, padding=10); frm.grid(sticky="nsew")
        ttk.Label(frm, text="Username").grid(row=0, column=0, sticky="w")
        ttk.Label(frm, text="PIN").grid(row=1, column=0, sticky="w", pady=(6,0))
        self.e_user = ttk.Entry(frm, width=26); self.e_user.grid(row=0, column=1, padx=(8,0))
        self.e_pin = ttk.Entry(frm, width=26, show="*"); self.e_pin.grid(row=1, column=1, padx=(8,0), pady=(6,0))
        btns = ttk.Frame(frm); btns.grid(row=2, column=0, columnspan=2, sticky="e", pady=(10,0))
        ttk.Button(btns, text="Cancel", command=self._cancel).pack(side="right")
        ttk.Button(btns, text="Login", command=self._login).pack(side="right", padx=(8,0))

        self.bind("<Return>", lambda e: self._login())

        # Force on top & center, repeat
        self.after(50, self._lift_center)
        self.after(500, self._lift_center)
        self.after(1000, self._lift_center)
        self.after(1750, self._lift_center)
        self.after(2500, self._lift_center)

    def _lift_center(self):
        try:
            self.update_idletasks()
            w, h = 360, 140
            sw = self.winfo_screenwidth(); sh = self.winfo_screenheight()
            x = max(0, (sw - w) // 2); y = max(0, (sh - h) // 3)
            self.geometry(f"{w}x{h}+{x}+{y}")
            self.attributes("-topmost", True)
            self.deiconify(); self.lift(); self.focus_force()
            self.e_user.focus_set()
            self.after(50, lambda: self.attributes("-topmost", False))
        except Exception as e:
            log("lift_center error: " + repr(e))

    def _login(self):
        ok, user, msg = verify_login(self.e_user.get().strip(), self.e_pin.get().strip())
        if not ok:
            messagebox.showerror("Login", msg or "Login failed."); return
        self.result = user; self.destroy()

    def _cancel(self):
        self.result = None; self.destroy()

class App(tk.Tk):
    def __init__(self, session):
        super().__init__()
        self.session = session
        self.title(f"Voyager IMTE Logger — {APP_VERSION}")
        self.geometry("1200x760")
        self._menu()
        self._build_ui()
        if HAS_RESYNC:
            self.after(300, self._resync_startup)

    def _menu(self):
        m = tk.Menu(self)
        tools = tk.Menu(m, tearoff=0)
        if HAS_RESYNC:
            tools.add_command(label="Resync Local → Network (this month)", command=self._resync_startup)
            tools.add_separator()
        tools.add_command(label="About", command=lambda: messagebox.showinfo("About", f"Voyager IMTE Logger\nVersion {APP_VERSION}"))
        m.add_cascade(label="Tools", menu=tools)
        self.config(menu=m)

    def _build_ui(self):
        status = ttk.Frame(self); status.pack(fill="x")
        ttk.Label(status, text=f"User: {self.session.username} ({self.session.role})").pack(side="right", padx=8)
        self.nb = ttk.Notebook(self); self.nb.pack(fill="both", expand=True)

        self.tabs = {}
        self.tabs["IMTE"] = IMTEUsageTab(self.nb, self.session); self.nb.add(self.tabs["IMTE"], text="IMTE Usage")
        self.tabs["BAKE"] = BakeoutsTab(self.nb, self.session); self.nb.add(self.tabs["BAKE"], text="Bakeouts")
        self.tabs["CLEAN"] = CleanlinessTab(self.nb, self.session); self.nb.add(self.tabs["CLEAN"], text="Cleanliness")
        self.tabs["POLY"] = PolymericsTab(self.nb, self.session); self.nb.add(self.tabs["POLY"], text="Polymerics")
        self.tabs["TENS"] = TensileTab(self.nb, self.session); self.nb.add(self.tabs["TENS"], text="Tensile")
        if self.session.role in ("admin","QA"):
            try:
                from tabs.admin import AdminTab
                self.tabs["ADMIN"] = AdminTab(self.nb, self.session); self.nb.add(self.tabs["ADMIN"], text="Users & Certs")
            except Exception as e:
                log("Admin tab failed: " + repr(e))
                messagebox.showwarning("Admin Tab", f"Admin tab failed to load:\n{e}")

    def _resync_startup(self):
        try:
            now = datetime.datetime.now()
            merged = resync_month(f"{now.year:04d}", f"{now.month:02d}")
            if merged:
                msg = "\n".join([f"{base}: {action}" for base, action in merged])
                messagebox.showinfo("Resync", msg)
        except Exception as e:
            log("Resync error: " + repr(e))

def _run():
    ensure_bootstrap_admin()
    root = tk.Tk(); root.withdraw()
    while True:
        dlg = LoginDialog(root)
        root.wait_window(dlg)
        if dlg.result: break
        if not messagebox.askretrycancel("Login required", "You must log in to continue."):
            return
    app = App(Session(dlg.result))
    app.mainloop()

if __name__ == "__main__":
    try:
        _run()
    except Exception:
        with open("startup_error.log", "a", encoding="utf-8") as f:
            f.write("Fatal:\n" + traceback.format_exc())
        try:
            tk.Tk().withdraw()
            messagebox.showerror("Startup Error", "A fatal error occurred. See startup_error.log")
        except Exception:
            pass
        sys.exit(1)