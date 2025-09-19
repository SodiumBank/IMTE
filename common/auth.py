# common/auth.py (rev for issued/expiry + helpers)
import os, csv, secrets, hmac, hashlib
from typing import Dict, Tuple, Optional, List
from config import LOCAL_ROOT, SHARE_ROOT
from common.csvio import ensure_dir

USERS_FILENAME = "users.csv"
CERTS_FILENAME = "user_certs.csv"

USER_HEADERS = ["username","full_name","role","is_active","pin_salt","pin_hash"]
# New schema includes 'issued' before 'expires' (back-compat read supports missing issued)
CERT_HEADERS = ["username","cert_code","cert_name","issued","expires","inspector_enabled"]

def _paths():
    users_net = os.path.join(SHARE_ROOT, USERS_FILENAME)
    users_loc = os.path.join(LOCAL_ROOT, USERS_FILENAME)
    certs_net = os.path.join(SHARE_ROOT, CERTS_FILENAME)
    certs_loc = os.path.join(LOCAL_ROOT, CERTS_FILENAME)
    ensure_dir(os.path.dirname(users_net)); ensure_dir(os.path.dirname(users_loc))
    ensure_dir(os.path.dirname(certs_net)); ensure_dir(os.path.dirname(certs_loc))
    return users_net, users_loc, certs_net, certs_loc

def _read_csv(path: str, default_headers: list):
    if not os.path.exists(path):
        return default_headers, []
    with open(path, "r", encoding="utf-8", newline="") as f:
        rdr = csv.reader(f)
        rows = list(rdr)
        if not rows:
            return default_headers, []
        hdr = rows[0]
        data = rows[1:]
        return hdr, data

def _write_csv(path: str, headers: list, rows: list):
    ensure_dir(os.path.dirname(path))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        for r in rows:
            w.writerow(r)
    os.replace(tmp, path)

def hash_pin(pin: str, salt_hex: Optional[str] = None) -> Tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    import hashlib, hmac
    dk = hashlib.pbkdf2_hmac("sha256", (pin or "").encode("utf-8"), salt, 200_000)
    return salt.hex(), dk.hex()

def verify_pin(pin: str, salt_hex: str, hash_hex: str) -> bool:
    try:
        import hashlib, hmac
        salt = bytes.fromhex(salt_hex or "")
        expected = bytes.fromhex(hash_hex or "")
        calc = hashlib.pbkdf2_hmac("sha256", (pin or "").encode("utf-8"), salt, 200_000)
        return hmac.compare_digest(calc, expected)
    except Exception:
        return False

def load_users() -> Dict[str, dict]:
    users_net, users_loc, *_ = _paths()
    # Prefer network; fallback to local
    for p in (users_net, users_loc):
        hdr, rows = _read_csv(p, USER_HEADERS)
        if rows:
            break
    else:
        hdr, rows = USER_HEADERS, []
    idx = {h:i for i,h in enumerate(hdr)}
    out = {}
    for r in rows:
        try:
            u = (r[idx.get("username",0)] or "").strip()
            if not u: continue
            out[u.lower()] = {
                "username": u,
                "full_name": r[idx.get("full_name",1)] if idx.get("full_name",1) < len(r) else "",
                "role": (r[idx.get("role",2)] if idx.get("role",2) < len(r) else "tech") or "tech",
                "is_active": (r[idx.get("is_active",3)] if idx.get("is_active",3) < len(r) else "true").lower() != "false",
                "pin_salt": r[idx.get("pin_salt",4)] if idx.get("pin_salt",4) < len(r) else "",
                "pin_hash": r[idx.get("pin_hash",5)] if idx.get("pin_hash",5) < len(r) else "",
            }
        except Exception:
            continue
    return out

def save_users(users: Dict[str, dict]):
    users_net, users_loc, *_ = _paths()
    rows = []
    for key in sorted(users.keys()):
        u = users[key]
        rows.append([
            u.get("username",""),
            u.get("full_name",""),
            u.get("role","tech"),
            "true" if u.get("is_active", True) else "false",
            u.get("pin_salt",""),
            u.get("pin_hash",""),
        ])
    for p in (users_net, users_loc):
        _write_csv(p, USER_HEADERS, rows)

def upsert_user(username: str, full_name: str, role: str, pin: Optional[str] = None, is_active: bool = True):
    users = load_users()
    key = (username or "").strip().lower()
    if not key:
        raise ValueError("username required")
    u = users.get(key, {"username": username.strip(), "full_name": full_name.strip(), "role": role.strip() or "tech", "is_active": is_active})
    u["username"] = username.strip()
    u["full_name"] = full_name.strip()
    u["role"] = (role or "tech").strip() or "tech"
    u["is_active"] = bool(is_active)
    if pin is not None and pin != "":
        salt, h = hash_pin(pin)
        u["pin_salt"] = salt; u["pin_hash"] = h
    users[key] = u
    save_users(users)

def ensure_bootstrap_admin():
    users = load_users()
    if "admin" not in users:
        salt, h = hash_pin("0987")
        users["admin"] = {"username":"admin","full_name":"Administrator","role":"admin","is_active":True,"pin_salt":salt,"pin_hash":h}
        save_users(users)

def verify_login(username: str, pin: str):
    ensure_bootstrap_admin()
    users = load_users()
    key = (username or "").strip().lower()
    u = users.get(key)
    if not u:
        return False, None, "User not found"
    if not u.get("is_active", True):
        return False, None, "User is inactive"
    if not verify_pin(pin or "", u.get("pin_salt",""), u.get("pin_hash","")):
        return False, None, "Invalid PIN"
    return True, u, ""

def _normalize_cert_row(idx, r):
    """Returns a dict with issued defaulting to ''. Works with old/new headers."""
    rec = {}
    rec["username"] = r[idx.get("username",0)] if idx.get("username",0) < len(r) else ""
    rec["cert_code"] = r[idx.get("cert_code",1)] if idx.get("cert_code",1) < len(r) else ""
    rec["cert_name"] = r[idx.get("cert_name",2)] if idx.get("cert_name",2) < len(r) else ""
    rec["issued"] = r[idx.get("issued", -1)] if (idx.get("issued", -1) != -1 and idx["issued"] < len(r)) else ""
    # If 'issued' not present (older files), attempt best-effort positional fallback
    if "issued" not in idx:
        rec["issued"] = ""
        rec["expires"] = r[idx.get("expires",3)] if idx.get("expires",3) < len(r) else ""
        rec["inspector_enabled"] = r[idx.get("inspector_enabled",4)] if idx.get("inspector_enabled",4) < len(r) else ""
    else:
        rec["expires"] = r[idx.get("expires",4)] if idx.get("expires",4) < len(r) else ""
        rec["inspector_enabled"] = r[idx.get("inspector_enabled",5)] if idx.get("inspector_enabled",5) < len(r) else ""
    return rec

def load_certs(username: Optional[str] = None):
    _, _, certs_net, certs_loc = _paths()
    # Prefer network
    for p in (certs_net, certs_loc):
        hdr, rows = _read_csv(p, CERT_HEADERS)
        if rows:
            break
    else:
        hdr, rows = CERT_HEADERS, []
    idx = {h:i for i,h in enumerate(hdr)}
    out = []
    for r in rows:
        rec = _normalize_cert_row(idx, r)
        if username and rec.get("username","").lower() != (username or "").lower():
            continue
        out.append(rec)
    return out

def save_certs(recs):
    _, _, certs_net, certs_loc = _paths()
    rows = []
    for rec in recs:
        rows.append([
            rec.get("username",""),
            rec.get("cert_code",""),
            rec.get("cert_name",""),
            rec.get("issued",""),
            rec.get("expires",""),
            "true" if str(rec.get("inspector_enabled","")).lower() in ("1","true","yes","y") else "false",
        ])
    for p in (certs_net, certs_loc):
        _write_csv(p, CERT_HEADERS, rows)

def upsert_cert(username: str, cert_code: str, cert_name: str, issued: str, expires: str, inspector_enabled: bool):
    recs = load_certs()
    keyu = (username or "").strip().lower()
    # replace if same username+code found
    newrecs = []
    replaced = False
    for r in recs:
        if r.get("username","").lower() == keyu and (r.get("cert_code","") or "") == (cert_code or ""):
            newrecs.append({
                "username": username.strip(),
                "cert_code": cert_code.strip(),
                "cert_name": cert_name.strip(),
                "issued": issued.strip(),
                "expires": expires.strip(),
                "inspector_enabled": bool(inspector_enabled),
            })
            replaced = True
        else:
            newrecs.append(r)
    if not replaced:
        newrecs.append({
            "username": username.strip(),
            "cert_code": cert_code.strip(),
            "cert_name": cert_name.strip(),
            "issued": issued.strip(),
            "expires": expires.strip(),
            "inspector_enabled": bool(inspector_enabled),
        })
    save_certs(newrecs)

def delete_cert(username: str, cert_code: str):
    recs = load_certs()
    keyu = (username or "").strip().lower()
    recs = [r for r in recs if not (r.get("username","").lower() == keyu and (r.get("cert_code","") or "") == (cert_code or ""))]
    save_certs(recs)
