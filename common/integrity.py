# common/integrity.py — HMAC signing + hash chain for monthly CSV logs
import os, hmac, hashlib, csv, datetime

# Expect these in your project config.py
from config import LOCAL_ROOT, SHARE_ROOT  # noqa: F401

SECRET_NAME = "audit_secret.key"

def _secret_path():
    # store secret under LOCAL_ROOT
    try:
        # Late import to avoid circulars in some app layouts
        from config import LOCAL_ROOT as _LOCAL_ROOT  # type: ignore
    except Exception:
        _LOCAL_ROOT = os.path.expanduser("~/.imte_logger")
    return os.path.join(_LOCAL_ROOT, SECRET_NAME)

def _ensure_parent(p):
    os.makedirs(os.path.dirname(p), exist_ok=True)

def get_site_secret():
    """Return the site-local HMAC secret. Creates it if missing.
    Stored only on the local workstation under LOCAL_ROOT. Keep this backed up
    and restricted. Losing it makes old .sig files unverifiable.
    """
    p = _secret_path()
    try:
        if os.path.exists(p):
            with open(p, "rb") as f:
                key = f.read()
            if key:
                return key
    except Exception:
        pass
    # generate new
    key = os.urandom(32)
    try:
        _ensure_parent(p)
        with open(p, "wb") as f:
            f.write(key)
    except Exception:
        # fallback ephemeral
        pass
    return key

def _h(data: bytes) -> str:
    return hmac.new(get_site_secret(), data, hashlib.sha256).hexdigest()

def _sig_path(csv_path: str) -> str:
    return csv_path + ".sig"

def _join(vals):
    return "|".join("" if v is None else str(v) for v in vals)

def _read_last_hash(sig_path):
    try:
        with open(sig_path, "r", encoding="utf-8") as f:
            lines = [ln.rstrip("\n") for ln in f]
        if not lines:
            return ""
        return lines[-1].split(",", 2)[-1]  # last value
    except Exception:
        return ""

def _calc_header_hash(header):
    return _h(_join(header).encode("utf-8"))

def update_sig_for_csv(csv_path: str, header: list, row: list):
    """Append a hash-chained HMAC entry to <csv_path>.sig.
    Format:
      0) header: HMAC(header)
      1..N) each row: ts, entry_id, HMAC(prev_hash|joined_row)
    This is idempotent per appended row order.
    """
    try:
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
        sig = _sig_path(csv_path)
        existed = os.path.exists(sig)
        with open(sig, "a", encoding="utf-8") as f:
            if not existed:
                hh = _calc_header_hash(header)
                f.write(f"HEADER,{hh}\n")
            prev = _read_last_hash(sig) if existed else _calc_header_hash(header)
            jrow = _join(row)
            cur = _h((prev + "|" + jrow).encode("utf-8"))
            # we try to extract timestamp and id for readability if present
            try:
                ts = row[1]
                eid = row[0]
            except Exception:
                ts = ""
                eid = ""
            f.write(f"{ts},{eid},{cur}\n")
    except Exception:
        # best effort; do not raise in UI path
        pass

def verify_csv(csv_path: str) -> (bool, str):
    """Verify the .sig against the CSV contents and return (ok, message)."""
    sig = _sig_path(csv_path)
    if not os.path.exists(csv_path):
        return False, "CSV missing"
    if not os.path.exists(sig):
        return False, "Signature missing"
    try:
        # read sig
        with open(sig, "r", encoding="utf-8") as f:
            sig_lines = [ln.rstrip("\n") for ln in f if ln.strip()]
        if not sig_lines or not sig_lines[0].startswith("HEADER,"):
            return False, "Signature header missing"
        header_hmac = sig_lines[0].split(",", 1)[1]

        # read csv
        import csv
        with open(csv_path, "r", encoding="utf-8", newline="") as f:
            rdr = csv.reader(f); rows = list(rdr)
        if not rows:
            return False, "CSV empty"
        header = rows[0]
        if header_hmac != _calc_header_hash(header):
            return False, "Header HMAC mismatch"

        prev = header_hmac
        # Build expected chain by re-hashing rows 1..N
        sig_rows = sig_lines[1:]
        if len(rows) - 1 != len(sig_rows):
            return False, "Row count mismatch vs .sig"

        for i, r in enumerate(rows[1:]):
            cur = _h((prev + "|" + "|".join(r)).encode("utf-8"))
            got = sig_rows[i].split(",")[-1]
            if cur != got:
                return False, f"Row {i+1} HMAC mismatch"
            prev = cur
        return True, "OK"
    except Exception as e:
        return False, f"Error: {e!r}"
