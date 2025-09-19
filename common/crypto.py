
import os, hmac, hashlib
from config import LOCAL_ROOT, USERS_CSV, USERS_SIG, USERCERTS_CSV, USERCERTS_SIG

SECRET_PATH = os.path.join(LOCAL_ROOT, "audit_secret.key")

def _load_or_create_secret():
    os.makedirs(LOCAL_ROOT, exist_ok=True)
    if os.path.exists(SECRET_PATH):
        with open(SECRET_PATH, "rb") as f: return f.read()
    key = os.urandom(32)
    with open(SECRET_PATH, "wb") as f: f.write(key)
    return key

_SITE_SECRET = _load_or_create_secret()

def sign_csv(csv_path, sig_path):
    if not os.path.exists(csv_path): return
    h = hashlib.sha256()
    with open(csv_path, "rb") as f:
        while True:
            chunk = f.read(8192)
            if not chunk: break
            h.update(chunk)
    mac = hmac.new(_SITE_SECRET, h.digest(), hashlib.sha256).hexdigest()
    with open(sig_path, "w", encoding="utf-8") as f:
        f.write(mac)

def verify_csv(csv_path, sig_path):
    try:
        with open(sig_path, "r", encoding="utf-8") as f: expect = f.read().strip()
    except Exception:
        return False
    h = hashlib.sha256()
    with open(csv_path, "rb") as f:
        while True:
            chunk = f.read(8192)
            if not chunk: break
            h.update(chunk)
    mac = hmac.new(_SITE_SECRET, h.digest(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(mac, expect)
