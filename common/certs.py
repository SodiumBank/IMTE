# common/certs.py
# Central certification catalog (code -> display name)
CERTS = {
    "ESD":               "ESD ANSI S20.20",
    "J-STD-001":         "J-STD-001",
    "NASA-STD-8739.1/6": "NASA-STD-8739.1/6",
    "IPC-A-610":         "IPC-A-610",
    "IPC/WHMA-A-620":    "IPC/WHMA-A-620",
}

def all_codes():
    return list(CERTS.keys())

def name_for(code: str) -> str:
    return CERTS.get(code, code or "")
