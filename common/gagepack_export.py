from __future__ import annotations
import os, sys, csv, tempfile, shutil
from typing import Tuple, List

FIELD_MAP_OPTIONS = {
    'asset': ['Asset Tag','Asset','Tag','Gage Number','GageNumber','Gage_No','Gage #','Gage','Instrument'],
    'make':  ['Make','Manufacturer','Mfr','Vendor'],
    'model': ['Model','Model #','Model Number'],
}
OPTIONAL_FIELDS = {
    'description':   ['Description','Gage Description','Item Description'],
    'location':      ['Location','Dept','Department'],
    'serial_number': ['Serial Number','SerialNumber','S/N','SN'],
    'status':        ['Status','Active','In Service','Service Status'],
    'last_cal':      ['Last Cal','Last Calibration','Last Calibration Date','Cal Date','LastCalDate','Date Last Calibrated'],
    'next_due':      ['Next Due','Cal Due','Due Date','Next Calibration Due','Next Cal Due','Due'],
}

def _exe_dir() -> str:
    # Works for source and PyInstaller onefile
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(sys.argv[0]))

def _root_out_path() -> str:
    try:
        from config import SHARE_ROOT
    except Exception:
        SHARE_ROOT = None
    if SHARE_ROOT:
        os.makedirs(SHARE_ROOT, exist_ok=True)
        return os.path.join(SHARE_ROOT, 'Calibration_Master.csv')
    return os.path.join(_exe_dir(), 'Calibration_Master.csv')

def _pick_field(cols: List[str], names: List[str]):
    cl = [c.lower() for c in cols]
    for n in names:
        if n.lower() in cl:
            return cols[cl.index(n.lower())]
    key = [n.replace(' ','').replace('_','').lower() for n in names]
    for c in cols:
        if c.replace(' ','').replace('_','').lower() in key:
            return c
    return None

def _open_csv_any(path):
    for enc in ('utf-8','utf-8-sig','latin-1'):
        try:
            return open(path, 'r', encoding=enc, newline='')
        except Exception:
            continue
    return open(path, 'r', errors='ignore', newline='')

def export_from_csv(csv_path: str, include_optional: bool=True) -> Tuple[bool,str,str]:
    if not os.path.exists(csv_path):
        return False, f'File not found: {csv_path}', ''
    out_csv = _root_out_path()
    try:
        with _open_csv_any(csv_path) as f:
            rows = list(csv.reader(f))
    except Exception as e:
        return False, f'CSV read failed: {e}', ''
    if not rows:
        return False, 'CSV appears to be empty.', ''
    header = [h.strip() for h in rows[0]]
    asset = _pick_field(header, FIELD_MAP_OPTIONS['asset'])
    make  = _pick_field(header, FIELD_MAP_OPTIONS['make'])
    model = _pick_field(header, FIELD_MAP_OPTIONS['model'])
    missing = [label for label, col in (('Asset Tag', asset), ('Make', make), ('Model', model)) if not col]
    if missing:
        return False, f"CSV missing required columns: {', '.join(missing)}. Found columns: {', '.join(header)}", ''

    opt = {}
    if include_optional:
        for k, opts in OPTIONAL_FIELDS.items():
            c = _pick_field(header, opts)
            if c: opt[k] = c

    idx = {name:i for i, name in enumerate(header)}
    def g(r, col):
        if not col: return ''
        i = idx.get(col, -1)
        return r[i].strip() if 0 <= i < len(r) else ''

    out_cols = ['Asset Tag','Make','Model']
    if include_optional:
        out_cols += ['Description','Location','Serial Number','Status','Last Cal','Next Due']

    os.makedirs(os.path.dirname(out_csv) or '.', exist_ok=True)
    rows_written = 0
    with open(out_csv, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(out_cols)
        for r in rows[1:]:
            at = (g(r, asset) or '').strip()
            if not at: continue
            out = [at, g(r, make), g(r, model)]
            if include_optional:
                out += [
                    g(r, opt.get('description','')) if opt.get('description') else '',
                    g(r, opt.get('location','')) if opt.get('location') else '',
                    g(r, opt.get('serial_number','')) if opt.get('serial_number') else '',
                    g(r, opt.get('status','')) if opt.get('status') else '',
                    g(r, opt.get('last_cal','')) if opt.get('last_cal') else '',
                    g(r, opt.get('next_due','')) if opt.get('next_due') else '',
                ]
            w.writerow(out); rows_written += 1
    if rows_written == 0:
        return False, 'CSV export produced 0 rows.', ''
    return True, f'Wrote {out_csv} ({rows_written} rows)', out_csv

def _odbc_driver_hint(py_bit: str) -> str:
    return (
        "No suitable Microsoft Access ODBC driver was found.\n\n"
        "Install the Microsoft Access Database Engine 2016 Redistributable matching your Python/EXE bitness "
        f"({py_bit}). Then restart the app.\n"
        "Look for a driver named like: 'Microsoft Access Driver (*.mdb, *.accdb)'.\n"
    )

def _copy_gpg_to_temp_mdb(db_path: str) -> str:
    temp_dir = tempfile.mkdtemp(prefix="gagepack_")
    temp_mdb = os.path.join(temp_dir, "gagepack_temp.mdb")
    shutil.copyfile(db_path, temp_mdb)
    return temp_mdb, temp_dir

def _select_access_drivers(all_drivers: List[str]) -> List[str]:
    cds = []
    for d in all_drivers:
        dl = d.lower()
        if 'access' in dl and 'text' not in dl and ('mdb' in dl or 'accdb' in dl):
            cds.append(d)
    if not cds:
        for d in all_drivers:
            dl = d.lower()
            if 'text' in dl: continue
            if 'mdb' in dl or 'accdb' in dl:
                cds.append(d)
    return cds

def export_from_gagepack(db_path: str, include_optional: bool=True) -> Tuple[bool,str,str]:
    try:
        import pyodbc
    except Exception as e:
        return False, f'ODBC connect failed: pyodbc not installed. ({e})', ''

    try:
        drivers = list(pyodbc.drivers())
    except Exception:
        drivers = []

    candidates = _select_access_drivers(drivers)
    if not candidates:
        py_bit = '64-bit' if sys.maxsize > 2**32 else '32-bit'
        return False, _odbc_driver_hint(py_bit), ''

    open_path = db_path
    cleanup_dir = None
    ext = os.path.splitext(db_path)[1].lower()
    if ext == '.gpg':
        try:
            open_path, cleanup_dir = _copy_gpg_to_temp_mdb(db_path)
        except Exception as e:
            return False, f'Could not stage .gpg for ODBC: {e}', ''

    if not os.path.exists(open_path):
        return False, f'File not found: {open_path}', ''

    cn = None
    cur = None
    last_error = None
    for dsn in reversed(candidates):  # try newest first
        try:
            cn = pyodbc.connect(f"DRIVER={{{dsn}}};DBQ={open_path};", autocommit=True)
            cur = cn.cursor()
            last_error = None
            break
        except Exception as e:
            last_error = e
            cn = None
            cur = None
            continue

    if cur is None:
        if cleanup_dir: shutil.rmtree(cleanup_dir, ignore_errors=True)
        return False, f'ODBC connect failed with candidates {candidates}: {last_error}', ''

    rows_written = 0
    try:
        CANDIDATE_TABLES = ['Gage','GageMaster','Gages','tblGage','tblGages','tblInstruments','Instruments','GAGES','GAUGE','MASTER_GAGES']
        tables = [r.table_name for r in cur.tables(tableType='TABLE')]
        # Make an ordered table list: Candidates first, then others
        ordered = [t for t in CANDIDATE_TABLES if t in tables] + [t for t in tables if t not in CANDIDATE_TABLES]

        out_cols = ['Asset Tag','Make','Model']
        if include_optional:
            out_cols += ['Description','Location','Serial Number','Status','Last Cal','Next Due']
        out_csv = _root_out_path()
        os.makedirs(os.path.dirname(out_csv) or '.', exist_ok=True)
        with open(out_csv, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f); w.writerow(out_cols)

            for table in ordered:
                cols = [r.column_name for r in cur.columns(table=table)]
                asset = _pick_field(cols, FIELD_MAP_OPTIONS['asset'])
                make  = _pick_field(cols, FIELD_MAP_OPTIONS['make'])
                model = _pick_field(cols, FIELD_MAP_OPTIONS['model'])
                if not all([asset, make, model]):
                    continue
                opt = {}
                if include_optional:
                    for k, opts in OPTIONAL_FIELDS.items():
                        c = _pick_field(cols, opts)
                        if c: opt[k] = c

                try:
                    rows = cur.execute(f'SELECT * FROM [{table}]').fetchall()
                except Exception:
                    continue
                if not rows:
                    # try next table
                    continue

                for rv in rows:
                    try:
                        rec = {c: getattr(rv, c) if hasattr(rv, c) else rv[idx] for idx, c in enumerate(cols)}
                    except Exception:
                        rec = dict(zip(cols, rv))
                    at = str(rec.get(asset) or '').strip()
                    if not at: continue
                    row = [at, str(rec.get(make) or '').strip(), str(rec.get(model) or '').strip()]
                    if include_optional:
                        row += [
                            str(rec.get(opt.get('description',''), '')).strip() if opt.get('description') else '',
                            str(rec.get(opt.get('location',''), '')).strip() if opt.get('location') else '',
                            str(rec.get(opt.get('serial_number',''), '')).strip() if opt.get('serial_number') else '',
                            str(rec.get(opt.get('status',''), '')).strip() if opt.get('status') else '',
                            str(rec.get(opt.get('last_cal',''), '')).strip() if opt.get('last_cal') else '',
                            str(rec.get(opt.get('next_due',''), '')).strip() if opt.get('next_due') else '',
                        ]
                    w.writerow(row); rows_written += 1
                # If we wrote rows from this table, we're done
                if rows_written > 0:
                    break
    finally:
        try:
            if cn is not None:
                cn.close()
        except Exception:
            pass
        if cleanup_dir:
            shutil.rmtree(cleanup_dir, ignore_errors=True)

    if rows_written == 0:
        return False, 'ODBC exported 0 rows. Try CSV export from GAGEpack.', ''
    return True, f'Wrote {out_csv} ({rows_written} rows)', out_csv

def prompt_and_export_from_dialog(parent=None, include_optional: bool=True, prefer_share: bool=False) -> Tuple[bool,str,str]:
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
    except Exception:
        return False, 'Tkinter not available', ''
    path = filedialog.askopenfilename(parent=parent, title='Select GAGEpack database (.gpg/.mdb/.accdb) or CSV',
                                      filetypes=[('GAGEpack/Access DB or CSV','*.gpg *.mdb *.accdb *.csv'),('All files','*.*')])
    if not path:
        return False, 'Cancelled', ''
    ext = os.path.splitext(path)[1].lower()
    if ext == '.csv':
        return export_from_csv(path, include_optional)
    ok, msg, out = export_from_gagepack(path, include_optional)
    if ok:
        return ok, msg, out
    if messagebox.askyesno('Calibration', msg + '\n\nDo you want to select a CSV exported from GAGEpack instead?'):
        csv_path = filedialog.askopenfilename(parent=parent, title='Select exported Calibration CSV',
                                              filetypes=[('CSV files','*.csv'),('All files','*.*')])
        if not csv_path:
            return False, 'Cancelled', ''
        return export_from_csv(csv_path, include_optional)
    return False, msg, ''
