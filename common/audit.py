
import os, csv, socket, platform, hashlib, json
from datetime import datetime
from .csvio import month_csv_path, write_row
from config import LOCAL_ROOT, SHARE_ROOT, APP_VER

AUDIT_HEADERS = ["ts_utc","ts_local","host","platform","app_version","actor","action","prefix","entry_id","payload_json","prev_hash","row_hash"]

def audit_log(app_version, actor, action, prefix, entry_id, payload: dict):
    lp = month_csv_path(LOCAL_ROOT, "AUDIT")
    sp = month_csv_path(SHARE_ROOT, "AUDIT")

    def last_hash(path):
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                rows = list(csv.reader(f))
            if len(rows) < 2: return ""
            hdr = rows[0]; idx = {h:i for i,h in enumerate(hdr)}
            if "row_hash" in idx and len(rows[-1]) > idx["row_hash"]:
                return rows[-1][idx["row_hash"]]
        except Exception:
            pass
        return ""

    prev = last_hash(sp) or last_hash(lp)
    ts_utc = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    ts_local = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    row = [
        ts_utc, ts_local, socket.gethostname(), f"{platform.system()} {platform.release()}",
        app_version, actor, action, prefix, entry_id, json.dumps(payload, ensure_ascii=False), prev, ""
    ]
    h = hashlib.sha256("|".join(row[:-1]).encode("utf-8")).hexdigest()
    row[-1] = h
    write_row(lp, AUDIT_HEADERS, row)
    try: write_row(sp, AUDIT_HEADERS, row)
    except Exception: pass
