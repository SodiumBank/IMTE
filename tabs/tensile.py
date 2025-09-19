
from datetime import datetime, timezone
from tkinter import ttk, messagebox, simpledialog
from config import TENSILE_HEADERS, TENSILE_FIELDS
from common.csvio import month_csv_path, write_row, update_csv_row
from common.utils import gen_short_id, local_ts_str, beep
from common.audit import audit_log
from common.gating import user_can_approve, prompt_reauth, user_has_required_certs
from .base import BaseLogTab

class TensileTab(BaseLogTab):
    def __init__(self, master, session):
        self.session = session
        fields = [("","user",22,"userbadge")] + TENSILE_FIELDS
        self.status_enabled = True
        show = ["Status"] + TENSILE_HEADERS
        super().__init__(master, "Tensile", "TENSILE", TENSILE_HEADERS, fields, show)

        for w in self.action_bar.winfo_children(): w.destroy()
        row = ttk.Frame(self.action_bar); row.pack(fill="x")
        ttk.Button(row, text="Save (Enter)", command=self.save).pack(side="left")
        ttk.Button(row, text="Reset (Esc)", command=self.reset).pack(side="left", padx=6)
        self.btn_approve = ttk.Button(row, text="Approve Selected", command=self.approve_selected); self.btn_approve.pack(side="left", padx=6)
        self._update_approve_state()

    def _compute_status(self, rec):
        return "Approved" if (rec.get("approved_by") and rec.get("approved_ts")) else "Pending"

    def _update_approve_state(self):
        ok = user_can_approve("TENSILE", self.session.username)
        try: self.btn_approve.configure(state=("normal" if ok else "disabled"))
        except Exception: pass

    def save(self):
        v = {k: x.get().strip() for k,x in self.vars.items()}
        need = [TENSILE_FIELDS[0][1], TENSILE_FIELDS[1][1]]
        if any(not v.get(k) for k in need):
            self.set_status("Missing required fields.", "fail"); beep(False); return
        entry_id = gen_short_id()
        ts_utc = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        ts_local = local_ts_str()
        row_payload = [v.get(h,"") for (_,h,_,_,*_) in TENSILE_FIELDS]
        row = [entry_id, ts_utc, ts_local, self.session.username] + row_payload + ["","","",""]
        lp = month_csv_path(self.session.local_root, "TENSILE"); write_row(lp, TENSILE_HEADERS, row)
        sp = month_csv_path(self.session.share_root, "TENSILE")
        try: write_row(sp, TENSILE_HEADERS, row)
        except Exception: pass
        self.set_status("Saved (Tensile).", "ok"); beep(True); self.reset()

    def approve_selected(self):
        if not user_can_approve("TENSILE", self.session.username):
            messagebox.showerror("Approve", "You are not authorized to approve Tensile entries."); return
        sel = self.tree.selection()
        if not sel: self.set_status("Select a row first.", "fail"); beep(False); return
        vals = self.tree.item(sel[0], "values")
        try:
            idx = {h:i for i,h in enumerate(self.show_cols)}
            entry_id = vals[idx["entry_id"]]
        except Exception:
            messagebox.showerror("Approve", "Cannot locate entry_id in the selected row."); return
        if not prompt_reauth(self, self.session):
            return
        note = simpledialog.askstring("Approval Note", "Optional note:", parent=self) or ""
        ts = local_ts_str()
        updates = {"approved_by": self.session.username, "approved_name": self.session.full_name, "approved_ts": ts, "approval_note": note}
        def _aud(before, after):
            audit_log(self.session.app_ver, self.session.username, "APPROVE", "TENSILE", entry_id, {"before": before, "after": after})
        lp = month_csv_path(self.session.local_root, "TENSILE")
        sp = month_csv_path(self.session.share_root, "TENSILE")
        update_csv_row(lp, TENSILE_HEADERS, entry_id, updates, "TENSILE", "approve", on_update=_aud)
        update_csv_row(sp, TENSILE_HEADERS, entry_id, updates, "TENSILE", "approve", on_update=_aud)
        self.set_status("Approved.", "ok"); beep(True); self.refresh_list()
