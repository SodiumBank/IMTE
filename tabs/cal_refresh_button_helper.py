from __future__ import annotations
import tkinter as tk
from tkinter import ttk, messagebox
from common.gagepack_export import prompt_and_export_from_dialog

def attach_cal_refresh_button(parent_frame, on_after_refresh=None, grid_opts=None):
    btn = ttk.Button(parent_frame, text="Refresh Cal Data…", command=lambda: _run_refresh(parent_frame, on_after_refresh))
    placed = False
    if grid_opts:
        try:
            btn.grid(**grid_opts); placed = True
        except Exception:
            placed = False
    if not placed:
        try: btn.pack(side="right", padx=(6,0))
        except Exception:
            try: btn.grid(row=0, column=99, sticky="e", padx=(6,0))
            except Exception: pass
    return btn

def _run_refresh(parent, on_after_refresh):
    ok, msg, out_path = prompt_and_export_from_dialog(parent)
    if ok:
        try: messagebox.showinfo("Calibration", f"Calibration master refreshed:\n{out_path}")
        finally:
            if callable(on_after_refresh):
                try: on_after_refresh()
                except Exception: pass
    else:
        if msg != "Cancelled":
            messagebox.showerror("Calibration", msg)
