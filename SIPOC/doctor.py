import sys, os, json
from pathlib import Path

EXPECTED = [
    "CHANGELOG.md",
    "SIPOC_Suite_Scope.md",
    "CHATGPT_README.md",
    "CHATGPT_LOG.md",
    "VERSION.txt",
    "Master_SIPOC_v0.5.xlsx",
    "sipoc_studio_plus.py",
    "sipoc_studio_lean.py",
    "hermes_bridge.py",
    "hermes_config.json",
    "Master_Index.xlsx",
    "file_audit.py",
]

def check_python():
    ok = sys.version_info >= (3,9)
    print(f"[{'OK' if ok else 'X '}] Python version: {sys.version.split()[0]} (>=3.9 required)")
    return ok

def check_imports():
    ok = True
    for m in ["pandas","openpyxl","matplotlib","tkinter"]:
        try:
            __import__(m)
            print(f"[OK] import {m}")
        except Exception as e:
            ok = False
            print(f"[X ] import {m} failed: {e}")
    return ok

def check_files(base: Path):
    ok = True
    for name in EXPECTED:
        p = base / name
        if p.exists():
            print(f"[OK] found {name}")
        else:
            ok = False
            print(f"[X ] missing {name}")
    return ok

def check_workbook(base: Path):
    p = base / "Master_SIPOC_v0.5.xlsx"
    try:
        from openpyxl import load_workbook
    except Exception as e:
        print(f"[X ] openpyxl not installed yet; skipping workbook checks: {e}")
        return False
    if not p.exists():
        print("[? ] workbook not present; skipping TAKT_S check")
        return False
    try:
        wb = load_workbook(p)
        names = [n.name for n in wb.defined_names.definedName]
        ok = "TAKT_S" in names
        print(f"[{'OK' if ok else 'X '}] workbook named range TAKT_S present")
        return ok
    except Exception as e:
        print(f"[X ] failed to open workbook: {e}")
        return False
    try:
        wb = load_workbook(p)
        names = [n.name for n in wb.defined_names.definedName]
        ok = "TAKT_S" in names
        print(f"[{'OK' if ok else 'X '}] workbook named range TAKT_S present")
        return ok
    except Exception as e:
        print(f"[X ] failed to open workbook: {e}")
        return False

def check_hermes_config(base: Path):
    p = base / "hermes_config.json"
    if not p.exists():
        print("[X ] hermes_config.json missing")
        return False
    try:
        cfg = json.loads(p.read_text(encoding='utf-8'))
        req = ["upstream_listen_port","downstream_host","downstream_port","log_csv","workbook_path","process_id","machine_name","append_to_workbook"]
        missing = [k for k in req if k not in cfg]
        if missing:
            print(f"[X ] hermes_config.json missing keys: {', '.join(missing)}")
            return False
        print("[OK] hermes_config.json parsed")
        return True
    except Exception as e:
        print(f"[X ] hermes_config.json invalid JSON: {e}")
        return False

def main():
    base = Path(__file__).resolve().parent
    print(f"== Doctor running in {base} ==")
    ok = True
    ok &= check_python()
    ok &= check_imports()
    ok &= check_files(base)
    ok &= check_workbook(base)
    ok &= check_hermes_config(base)
    print("== Result: {} ==".format("READY" if ok else "ISSUES FOUND"))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()