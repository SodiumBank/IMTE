
from datetime import datetime, timezone
from common.utils import gen_short_id, local_ts_str, beep
from common.csvio import month_csv_path, write_row
from .base import BaseLogTab

def make_simple_tab(master, session, title, prefix, headers, fields):
    class _T(BaseLogTab):
        def save(self_inner):
            v = {k: x.get().strip() for k,x in self_inner.vars.items()}
            if any(not v.get(f[1]) for f in fields[:2]):
                self_inner.set_status("Missing required fields.", "fail"); beep(False); return
            entry_id = gen_short_id()
            row_payload = [v.get(h,"") for (_,h,_,_,*_) in fields]
            ts_utc = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
            ts_local = local_ts_str()
            row = [entry_id, ts_utc, ts_local, session.username] + row_payload
            lp = month_csv_path(session.local_root, prefix); write_row(lp, headers, row)
            sp = month_csv_path(session.share_root, prefix)
            try: write_row(sp, headers, row)
            except Exception: pass
            self_inner.set_status(f"Saved ({title}).", "ok"); beep(True); self_inner.reset()
    return _T(master, title, prefix, headers, fields, headers)
