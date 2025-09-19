
import platform, secrets, time
from datetime import datetime

def local_ts_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def gen_short_id():
    def _b32(n, length):
        alphabet = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
        out = []
        for _ in range(length):
            out.append(alphabet[n & 31])
            n >>= 5
        return "".join(reversed(out))
    t = int(time.time() * 50) & ((1<<35)-1)
    r = secrets.randbits(25)
    return _b32((t<<25) | r, 8)

def beep(ok=True):
    try:
        if platform.system() == "Windows":
            import winsound
            winsound.MessageBeep(winsound.MB_ICONASTERISK if ok else winsound.MB_ICONHAND)
    except Exception:
        pass
