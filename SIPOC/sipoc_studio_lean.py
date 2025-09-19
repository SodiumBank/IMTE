
import os, uuid, math, datetime as dt
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

WORKBOOK = os.path.join(os.path.dirname(__file__), "Master_SIPOC_v0.4.xlsx")

def safe_float(x, default=0.0):
    try: return float(x)
    except: return default

class Model:
    def __init__(self, path=WORKBOOK):
        self.path = path
        self.load()
    def load(self):
        xl = pd.ExcelFile(self.path)
        get = lambda name: (pd.read_excel(self.path, sheet_name=name) if name in xl.sheet_names else pd.DataFrame())
        self.registry = get("Registry")
        self.lib = get("Process_Library")
        self.ft = get("Flow_Templates")
        self.fs = get("Flow_Steps")
        self.kpi = get("KPI_Actuals")
        self.ts = get("Time_Studies")
        self.cap = get("Capability_Matrix")
        self.cost = get("Cost_Rates")
        self.est = get("Estimations")
        self.rex = get("Routing_Exports")
        # Lean/6σ
        self.takt = get("Takt_Inputs")
        self.oee = get("OEE_Logs")
        self.spc = get("SPC_Datasets")
        self.pfmea = get("PFMEA")
        self.cplan = get("Control_Plan")
        self.smed = get("SMED_Studies")
        self.fives = get("5S_Audits")
        self.kanban = get("Kanban_Params")
        self.a3 = get("A3_Reports")
        self.ctq = get("CTQ_Matrix")
        self.grr = get("GageRR_Studies")
        self.andon = get("Andon_Events")
    def save(self):
        with pd.ExcelWriter(self.path, engine="openpyxl", mode="w") as w:
            # core
            if not self.registry.empty: self.registry.to_excel(w, index=False, sheet_name="Registry")
            self.lib.to_excel(w, index=False, sheet_name="Process_Library")
            self.ft.to_excel(w, index=False, sheet_name="Flow_Templates")
            self.fs.to_excel(w, index=False, sheet_name="Flow_Steps")
            self.kpi.to_excel(w, index=False, sheet_name="KPI_Actuals")
            self.ts.to_excel(w, index=False, sheet_name="Time_Studies")
            self.cap.to_excel(w, index=False, sheet_name="Capability_Matrix")
            self.cost.to_excel(w, index=False, sheet_name="Cost_Rates")
            self.est.to_excel(w, index=False, sheet_name="Estimations")
            self.rex.to_excel(w, index=False, sheet_name="Routing_Exports")
            # lean
            self.takt.to_excel(w, index=False, sheet_name="Takt_Inputs")
            self.oee.to_excel(w, index=False, sheet_name="OEE_Logs")
            self.spc.to_excel(w, index=False, sheet_name="SPC_Datasets")
            self.pfmea.to_excel(w, index=False, sheet_name="PFMEA")
            self.cplan.to_excel(w, index=False, sheet_name="Control_Plan")
            self.smed.to_excel(w, index=False, sheet_name="SMED_Studies")
            self.fives.to_excel(w, index=False, sheet_name="5S_Audits")
            self.kanban.to_excel(w, index=False, sheet_name="Kanban_Params")
            self.a3.to_excel(w, index=False, sheet_name="A3_Reports")
            self.ctq.to_excel(w, index=False, sheet_name="CTQ_Matrix")
            self.grr.to_excel(w, index=False, sheet_name="GageRR_Studies")
            self.andon.to_excel(w, index=False, sheet_name="Andon_Events")

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SIPOC Studio — Lean & Six Sigma")
        self.geometry("1400x820")
        self.model = Model(WORKBOOK)
        self._build_ui()

    def _build_ui(self):
        men = tk.Menu(self); self.config(menu=men)
        fm = tk.Menu(men, tearoff=0)
        fm.add_command(label="Open Workbook…", command=self._open_wb)
        fm.add_command(label="Save", command=self._save)
        fm.add_separator()
        fm.add_command(label="Exit", command=self.destroy)
        men.add_cascade(label="File", menu=fm)

        self.nb = ttk.Notebook(self); self.nb.pack(fill=tk.BOTH, expand=True)

        # Tabs
        self.tab_takt = ttk.Frame(self.nb); self.nb.add(self.tab_takt, text="Takt & Capacity")
        self.tab_oee = ttk.Frame(self.nb); self.nb.add(self.tab_oee, text="OEE Logger")
        self.tab_spc = ttk.Frame(self.nb); self.nb.add(self.tab_spc, text="SPC & Capability")
        self.tab_pfmea = ttk.Frame(self.nb); self.nb.add(self.tab_pfmea, text="PFMEA & Control Plan")
        self.tab_smed = ttk.Frame(self.nb); self.nb.add(self.tab_smed, text="SMED & 5S")
        self.tab_yama = ttk.Frame(self.nb); self.nb.add(self.tab_yama, text="Yamazumi & Balance")
        self.tab_kan = ttk.Frame(self.nb); self.nb.add(self.tab_kan, text="Kanban Sizing")
        self.tab_export = ttk.Frame(self.nb); self.nb.add(self.tab_export, text="Exports")

        self._build_takt(); self._build_oee(); self._build_spc(); self._build_pfmea()
        self._build_smed(); self._build_yama(); self._build_kanban(); self._build_exports()

    # ---------- Takt & Capacity ----------
    def _build_takt(self):
        frm = ttk.Frame(self.tab_takt); frm.pack(fill=tk.X, padx=8, pady=8)
        self.ent_prod = ttk.Entry(frm, width=20); self.ent_prod.insert(0,"Std PCB"); self.ent_prod.grid(row=0, column=1, padx=4)
        self.ent_dmd = ttk.Entry(frm, width=10); self.ent_dmd.insert(0,"100"); self.ent_dmd.grid(row=0, column=3, padx=4)
        self.ent_avail = ttk.Entry(frm, width=10); self.ent_avail.insert(0,"450"); self.ent_avail.grid(row=0, column=5, padx=4)
        self.ent_shifts = ttk.Entry(frm, width=6); self.ent_shifts.insert(0,"1"); self.ent_shifts.grid(row=0, column=7, padx=4)
        self.ent_breaks = ttk.Entry(frm, width=6); self.ent_breaks.insert(0,"30"); self.ent_breaks.grid(row=0, column=9, padx=4)
        self.ent_down = ttk.Entry(frm, width=6); self.ent_down.insert(0,"20"); self.ent_down.grid(row=0, column=11, padx=4)
        ttk.Label(frm, text="Product").grid(row=0, column=0, sticky="w")
        ttk.Label(frm, text="Demand/day").grid(row=0, column=2, sticky="w")
        ttk.Label(frm, text="Avail min/shift").grid(row=0, column=4, sticky="w")
        ttk.Label(frm, text="Shifts/day").grid(row=0, column=6, sticky="w")
        ttk.Label(frm, text="Breaks (min)").grid(row=0, column=8, sticky="w")
        ttk.Label(frm, text="Planned DT (min)").grid(row=0, column=10, sticky="w")
        ttk.Button(frm, text="Compute Takt & Compare Flow", command=self._takt_compute).grid(row=0, column=12, padx=8)

        self.lbl_takt = ttk.Label(self.tab_takt, text="Takt: —"); self.lbl_takt.pack(anchor="w", padx=8)
        ttk.Label(self.tab_takt, text="Select Flow").pack(anchor="w", padx=8)
        self.cb_flow = ttk.Combobox(self.tab_takt, values=self.model.ft["Flow_ID"].tolist(), width=30)
        self.cb_flow.pack(anchor="w", padx=8, pady=4)

    def _takt_compute(self):
        prod = self.ent_prod.get().strip()
        daily = safe_float(self.ent_dmd.get(), 0)
        avail = safe_float(self.ent_avail.get(), 0)
        shifts = safe_float(self.ent_shifts.get(), 1)
        breaks = safe_float(self.ent_breaks.get(), 0)
        down = safe_float(self.ent_down.get(), 0)
        net_minutes = max(avail - breaks - down, 0) * shifts
        if daily <= 0 or net_minutes <= 0:
            messagebox.showwarning("Inputs", "Demand and available minutes must be > 0."); return
        takt_s = (net_minutes * 60.0) / daily
        self.lbl_takt.config(text=f"Takt time: {takt_s:.1f} s/unit")

        # Save an entry
        row = {"Product": prod, "Daily_Demand": daily, "Available_Time_min_per_shift": avail, "Shifts_per_day": shifts, "Breaks_min": breaks, "Planned_Downtime_min": down, "Notes": ""}
        self.model.takt = pd.concat([self.model.takt, pd.DataFrame([row])], ignore_index=True)
        self._save()

        # Compare to selected flow
        fid = self.cb_flow.get().strip()
        if not fid: return
        fs = self.model.fs[self.model.fs["Flow_ID"]==fid].sort_values("Seq")
        if fs.empty:
            messagebox.showinfo("Flow", "No steps in selected flow."); return
        # Use CT_s_override or Library CT
        lib = self.model.lib.set_index(["Process_ID","Step_Code"]) if not self.model.lib.empty else None
        steps = []
        for _, r in fs.iterrows():
            ct = None
            if not pd.isna(r.get("CT_s_override", None)):
                ct = safe_float(r["CT_s_override"], 0)
            elif lib is not None and (r["Process_ID"], r["Step_Code"]) in lib.index:
                ct = safe_float(lib.loc[(r["Process_ID"], r["Step_Code"])]["CT_s"], 0)
            steps.append((r["Step_Name"], ct))
        # Plot step CT vs takt
        names = [s[0] for s in steps]; cts = [s[1] for s in steps]
        plt.figure()
        plt.bar(names, cts)
        plt.axhline(y=takt_s)  # Takt line
        plt.title(f"Cycle Time vs Takt — {fid}")
        plt.ylabel("Seconds per unit")
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        plt.show()

    # ---------- OEE Logger ----------
    def _build_oee(self):
        frm = ttk.Frame(self.tab_oee); frm.pack(fill=tk.X, padx=8, pady=8)
        self.ent_oee_pid = ttk.Entry(frm, width=10); self.ent_oee_pid.grid(row=0, column=1, padx=4)
        self.ent_oee_mac = ttk.Entry(frm, width=10); self.ent_oee_mac.grid(row=0, column=3, padx=4)
        self.ent_oee_pt = ttk.Entry(frm, width=8); self.ent_oee_pt.insert(0,"480"); self.ent_oee_pt.grid(row=0, column=5, padx=4)
        self.ent_oee_rt = ttk.Entry(frm, width=8); self.ent_oee_rt.insert(0,"420"); self.ent_oee_rt.grid(row=0, column=7, padx=4)
        self.ent_oee_dt = ttk.Entry(frm, width=8); self.ent_oee_dt.insert(0,"60"); self.ent_oee_dt.grid(row=0, column=9, padx=4)
        self.ent_oee_good = ttk.Entry(frm, width=8); self.ent_oee_good.insert(0,"900"); self.ent_oee_good.grid(row=0, column=11, padx=4)
        self.ent_oee_total = ttk.Entry(frm, width=8); self.ent_oee_total.insert(0,"1000"); self.ent_oee_total.grid(row=0, column=13, padx=4)
        ttk.Label(frm, text="Process").grid(row=0, column=0, sticky="w")
        ttk.Label(frm, text="Machine").grid(row=0, column=2, sticky="w")
        ttk.Label(frm, text="Planned min").grid(row=0, column=4, sticky="w")
        ttk.Label(frm, text="Run min").grid(row=0, column=6, sticky="w")
        ttk.Label(frm, text="Down min").grid(row=0, column=8, sticky="w")
        ttk.Label(frm, text="Good").grid(row=0, column=10, sticky="w")
        ttk.Label(frm, text="Total").grid(row=0, column=12, sticky="w")
        ttk.Button(frm, text="Log OEE", command=self._oee_log).grid(row=0, column=14, padx=8)
        ttk.Button(frm, text="Plot OEE Trend", command=self._oee_plot).grid(row=0, column=15)

        cols = ["Date","Process_ID","Machine","Availability","Performance","Quality","OEE","Notes"]
        self.gv_oee = ttk.Treeview(self.tab_oee, columns=cols, show="headings")
        for c in cols: self.gv_oee.heading(c, text=c); self.gv_oee.column(c, width=120, anchor="w")
        self.gv_oee.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)
        self._refresh_oee()

    def _oee_log(self):
        pt = safe_float(self.ent_oee_pt.get(), 0); rt = safe_float(self.ent_oee_rt.get(), 0); dtm = safe_float(self.ent_oee_dt.get(), 0)
        good = safe_float(self.ent_oee_good.get(), 0); total = safe_float(self.ent_oee_total.get(), 1)
        avail = (rt - dtm) / pt if pt > 0 else 0
        perf = (total / rt) / (total / max(rt,1e-6)) if rt > 0 else 1  # simplified; replace with ideal ct if known
        qual = good / total if total > 0 else 0
        oee = max(avail,0) * max(perf,0) * max(qual,0)
        row = {"Date": dt.datetime.now(), "Process_ID": self.ent_oee_pid.get().strip(), "Machine": self.ent_oee_mac.get().strip(),
               "Planned_Time_min": pt, "Run_Time_min": rt, "Downtime_min": dtm, "Good_Count": good, "Total_Count": total,
               "Availability": avail, "Performance": perf, "Quality": qual, "OEE": oee, "Notes": ""}
        self.model.oee = pd.concat([self.model.oee, pd.DataFrame([row])], ignore_index=True)
        self._save(); self._refresh_oee()

    def _refresh_oee(self):
        for i in getattr(self, "gv_oee", []).get_children(): self.gv_oee.delete(i)
        if self.model.oee.empty: return
        df = self.model.oee.sort_values("Date", ascending=False)
        for _, r in df.iterrows():
            self.gv_oee.insert("", "end", values=[
                pd.to_datetime(r["Date"]).strftime("%Y-%m-%d %H:%M"),
                r.get("Process_ID",""), r.get("Machine",""),
                round(safe_float(r.get("Availability",0))*100,1),
                round(safe_float(r.get("Performance",0))*100,1),
                round(safe_float(r.get("Quality",0))*100,1),
                round(safe_float(r.get("OEE",0))*100,1),
                r.get("Notes","")
            ])

    def _oee_plot(self):
        if self.model.oee.empty: 
            messagebox.showinfo("OEE","No OEE logs."); return
        df = self.model.oee.copy().sort_values("Date")
        plt.figure()
        plt.plot(pd.to_datetime(df["Date"]), df["OEE"]*100, marker="o")
        plt.title("OEE Trend")
        plt.ylabel("OEE (%)")
        plt.tight_layout(); plt.show()

    # ---------- SPC & Capability ----------
    def _build_spc(self):
        frm = ttk.Frame(self.tab_spc); frm.pack(fill=tk.X, padx=8, pady=8)
        ttk.Label(frm, text="Process").grid(row=0, column=0, sticky="w")
        self.ent_spc_pid = ttk.Entry(frm, width=12); self.ent_spc_pid.grid(row=0, column=1, padx=4)
        ttk.Label(frm, text="KPI").grid(row=0, column=2, sticky="w")
        self.ent_spc_kpi = ttk.Entry(frm, width=20); self.ent_spc_kpi.grid(row=0, column=3, padx=4)
        ttk.Label(frm, text="LSL").grid(row=0, column=4, sticky="w")
        self.ent_spc_lsl = ttk.Entry(frm, width=8); self.ent_spc_lsl.grid(row=0, column=5, padx=4)
        ttk.Label(frm, text="USL").grid(row=0, column=6, sticky="w")
        self.ent_spc_usl = ttk.Entry(frm, width=8); self.ent_spc_usl.grid(row=0, column=7, padx=4)
        ttk.Button(frm, text="Plot I-MR", command=self._spc_imr).grid(row=0, column=8, padx=6)
        ttk.Button(frm, text="Capability (Cp/Cpk)", command=self._capability).grid(row=0, column=9)

        ttk.Label(self.tab_spc, text="Tip: Pulls data from KPI_Actuals or SPC_Datasets for the chosen Process/KPI.").pack(anchor="w", padx=8)

    def _spc_imr(self):
        pid = self.ent_spc_pid.get().strip()
        k = self.ent_spc_kpi.get().strip()
        if not pid or not k:
            messagebox.showinfo("Inputs","Enter Process and KPI."); return
        # Prefer SPC_Datasets; fallback KPI_Actuals
        df = self.model.spc
        if df.empty:
            df = self.model.kpi.rename(columns={"Value":"Value"})
            df = df[(df["Process_ID"]==pid) & (df["KPI_Name"]==k)][["Date","Value"]].copy()
        else:
            df = df[(df["Process_ID"]==pid) & (df["KPI_Name"]==k)][["Date","Value"]].copy()
        if df.empty:
            messagebox.showinfo("No data","No points found."); return
        df = df.sort_values("Date")
        x = df["Value"].astype(float).values
        # Individuals chart
        mean = np.mean(x); sigma = np.std(x, ddof=1) if len(x)>1 else 0.0
        ucl = mean + 3*sigma; lcl = mean - 3*sigma
        plt.figure()
        plt.plot(df["Date"], x, marker="o")
        plt.axhline(y=mean)
        plt.axhline(y=ucl)
        plt.axhline(y=lcl)
        plt.title(f"I Chart — {pid}/{k}")
        plt.tight_layout(); plt.show()

        # Moving range
        if len(x)>=2:
            mr = np.abs(np.diff(x))
            mr_bar = np.mean(mr)
            d4 = 3.267  # for n=2
            ucl_mr = d4*mr_bar
            plt.figure()
            plt.plot(df["Date"].iloc[1:], mr, marker="o")
            plt.axhline(y=mr_bar)
            plt.axhline(y=ucl_mr)
            plt.title(f"MR Chart — {pid}/{k}")
            plt.tight_layout(); plt.show()

    def _capability(self):
        pid = self.ent_spc_pid.get().strip(); k = self.ent_spc_kpi.get().strip()
        if not pid or not k:
            messagebox.showinfo("Inputs","Enter Process and KPI."); return
        lsl = self.ent_spc_lsl.get().strip(); usl = self.ent_spc_usl.get().strip()
        try: lsl = float(lsl)
        except: lsl = None
        try: usl = float(usl)
        except: usl = None
        df = self.model.spc
        if df.empty:
            df = self.model.kpi[(self.model.kpi["Process_ID"]==pid) & (self.model.kpi["KPI_Name"]==k)][["Date","Value"]].copy()
        else:
            df = df[(df["Process_ID"]==pid) & (df["KPI_Name"]==k)][["Date","Value"]].copy()
        if df.empty:
            messagebox.showinfo("No data","No points found."); return
        x = df["Value"].astype(float).values
        mu = np.mean(x); sigma = np.std(x, ddof=1) if len(x)>1 else 0.0
        cp = cpl = cpu = cpk = None
        if lsl is not None and usl is not None and sigma>0:
            cp = (usl - lsl) / (6*sigma)
            cpl = (mu - lsl) / (3*sigma)
            cpu = (usl - mu) / (3*sigma)
            cpk = min(cpl, cpu)
        msg = f"n={len(x)}, mean={mu:.3f}, sigma={sigma:.3f}"
        if cp is not None:
            msg += f"\nCp={cp:.2f}, Cpk={cpk:.2f} (Cpl={cpl:.2f}, Cpu={cpu:.2f})"
        messagebox.showinfo("Capability", msg)

    # ---------- PFMEA & Control Plan ----------
    def _build_pfmea(self):
        top = ttk.Frame(self.tab_pfmea); top.pack(fill=tk.X, padx=8, pady=6)
        ttk.Button(top, text="Add PFMEA Row", command=self._pfmea_add).pack(side=tk.LEFT)
        ttk.Button(top, text="Delete Selected", command=self._pfmea_del).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Save", command=self._save).pack(side=tk.RIGHT)

        cols = ["Process_ID","Step_Code","Failure_Mode","Effect","Severity","Cause","Occurrence","Detection","RPN","Control_Preventive","Control_Detective","Action","Owner","Target_Date","Status"]
        self.gv_pf = ttk.Treeview(self.tab_pfmea, columns=cols, show="headings", height=12)
        for c in cols: self.gv_pf.heading(c, text=c); self.gv_pf.column(c, width=120, anchor="w")
        self.gv_pf.pack(fill=tk.X, padx=8, pady=6)
        self._refresh_pf()

        ttk.Separator(self.tab_pfmea, orient="horizontal").pack(fill=tk.X, pady=6)

        top2 = ttk.Frame(self.tab_pfmea); top2.pack(fill=tk.X, padx=8, pady=6)
        ttk.Button(top2, text="Add Control Plan Row", command=self._cplan_add).pack(side=tk.LEFT)
        ttk.Button(top2, text="Delete Selected", command=self._cplan_del).pack(side=tk.LEFT, padx=6)

        cols2 = ["Process_ID","Step_Code","CTQ","Characteristic","Spec_LSL","Spec_USL","Method_Measure","Sample_Size","Frequency","Reaction_Plan","Record"]
        self.gv_cp = ttk.Treeview(self.tab_pfmea, columns=cols2, show="headings", height=10)
        for c in cols2: self.gv_cp.heading(c, text=c); self.gv_cp.column(c, width=120, anchor="w")
        self.gv_cp.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)
        self._refresh_cplan()

    def _refresh_pf(self):
        for i in self.gv_pf.get_children(): self.gv_pf.delete(i)
        df = self.model.pfmea.copy()
        if not df.empty:
            df["RPN"] = pd.to_numeric(df.get("Severity",0), errors="coerce").fillna(0)*pd.to_numeric(df.get("Occurrence",0), errors="coerce").fillna(0)*pd.to_numeric(df.get("Detection",0), errors="coerce").fillna(0)
        for _, r in df.iterrows():
            self.gv_pf.insert("", "end", values=[r.get(c,"") for c in self.gv_pf["columns"]])

    def _pfmea_add(self):
        row = {"Process_ID":"", "Step_Code":"", "Failure_Mode":"", "Effect":"", "Severity":9, "Cause":"", "Occurrence":3, "Detection":3, "RPN":81, "Control_Preventive":"", "Control_Detective":"", "Action":"", "Owner":"", "Target_Date":"", "Status":"Open"}
        self.model.pfmea = pd.concat([self.model.pfmea, pd.DataFrame([row])], ignore_index=True)
        self._refresh_pf()

    def _pfmea_del(self):
        sel = self.gv_pf.selection()
        if not sel: return
        vals = [self.gv_pf.item(s)["values"][:3] for s in sel]  # (Process_ID, Step_Code, Failure_Mode)
        df = self.model.pfmea
        mask = ~df.apply(lambda r: [r.get("Process_ID",""), r.get("Step_Code",""), r.get("Failure_Mode","")] in vals, axis=1)
        self.model.pfmea = df[mask].reset_index(drop=True)
        self._refresh_pf()

    def _refresh_cplan(self):
        for i in self.gv_cp.get_children(): self.gv_cp.delete(i)
        for _, r in self.model.cplan.iterrows():
            self.gv_cp.insert("", "end", values=[r.get(c,"") for c in self.gv_cp["columns"]])

    def _cplan_add(self):
        row = {"Process_ID":"", "Step_Code":"", "CTQ":"", "Characteristic":"", "Spec_LSL":"", "Spec_USL":"", "Method_Measure":"", "Sample_Size":"", "Frequency":"", "Reaction_Plan":"", "Record":""}
        self.model.cplan = pd.concat([self.model.cplan, pd.DataFrame([row])], ignore_index=True)
        self._refresh_cplan()

    def _cplan_del(self):
        sel = self.gv_cp.selection()
        if not sel: return
        vals = [self.gv_cp.item(s)["values"][:3] for s in sel]  # (Process_ID, Step_Code, CTQ)
        df = self.model.cplan
        mask = ~df.apply(lambda r: [r.get("Process_ID",""), r.get("Step_Code",""), r.get("CTQ","")] in vals, axis=1)
        self.model.cplan = df[mask].reset_index(drop=True)
        self._refresh_cplan()

    # ---------- SMED & 5S ----------
    def _build_smed(self):
        top = ttk.Frame(self.tab_smed); top.pack(fill=tk.X, padx=8, pady=6)
        ttk.Button(top, text="Add SMED Step", command=self._smed_add).pack(side=tk.LEFT)
        ttk.Button(top, text="Delete Selected", command=self._smed_del).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Summarize Changeover", command=self._smed_summary).pack(side=tk.LEFT, padx=6)

        cols = ["Process_ID","Machine","Changeover_ID","Step","Internal_or_External","Duration_s","Notes"]
        self.gv_smed = ttk.Treeview(self.tab_smed, columns=cols, show="headings", height=12)
        for c in cols: self.gv_smed.heading(c, text=c); self.gv_smed.column(c, width=140, anchor="w")
        self.gv_smed.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)
        self._refresh_smed()

        ttk.Separator(self.tab_smed, orient="horizontal").pack(fill=tk.X, pady=6)

        top2 = ttk.Frame(self.tab_smed); top2.pack(fill=tk.X, padx=8, pady=6)
        ttk.Button(top2, text="Add 5S Audit", command=self._5s_add).pack(side=tk.LEFT)
        ttk.Button(top2, text="Delete Selected", command=self._5s_del).pack(side=tk.LEFT, padx=6)
        ttk.Button(top2, text="Plot 5S Trend", command=self._5s_plot).pack(side=tk.LEFT, padx=6)

        cols2 = ["Area","Date","Score_Sort","Score_SetInOrder","Score_Shine","Score_Standardize","Score_Sustain","Findings","Owner","Actions"]
        self.gv_5s = ttk.Treeview(self.tab_smed, columns=cols2, show="headings", height=10)
        for c in cols2: self.gv_5s.heading(c, text=c); self.gv_5s.column(c, width=140, anchor="w")
        self.gv_5s.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)
        self._refresh_5s()

    def _smed_add(self):
        row = {"Process_ID":"", "Machine":"", "Changeover_ID":"CO-"+uuid.uuid4().hex[:6].upper(), "Step":"", "Internal_or_External":"Internal", "Duration_s":0, "Notes":""}
        self.model.smed = pd.concat([self.model.smed, pd.DataFrame([row])], ignore_index=True)
        self._refresh_smed()

    def _smed_del(self):
        sel = self.gv_smed.selection()
        if not sel: return
        ids = [self.gv_smed.item(s)["values"][2] for s in sel]  # Changeover_ID
        df = self.model.smed
        mask = ~df["Changeover_ID"].isin(ids)
        self.model.smed = df[mask].reset_index(drop=True)
        self._refresh_smed()

    def _smed_summary(self):
        if self.model.smed.empty:
            messagebox.showinfo("SMED","No changeover data."); return
        df = self.model.smed.copy()
        # Sum by Changeover_ID and type
        piv = df.pivot_table(index="Changeover_ID", columns="Internal_or_External", values="Duration_s", aggfunc="sum", fill_value=0).reset_index()
        # plot total changeover times
        totals = df.groupby("Changeover_ID")["Duration_s"].sum().reset_index()
        plt.figure()
        plt.bar(totals["Changeover_ID"], totals["Duration_s"])
        plt.title("Changeover Time by CO ID")
        plt.ylabel("Seconds")
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout(); plt.show()

    def _refresh_smed(self):
        for i in self.gv_smed.get_children(): self.gv_smed.delete(i)
        for _, r in self.model.smed.iterrows():
            self.gv_smed.insert("", "end", values=[r.get(c,"") for c in self.gv_smed["columns"]])

    def _5s_add(self):
        row = {"Area":"", "Date": dt.datetime.now(), "Score_Sort":3, "Score_SetInOrder":3, "Score_Shine":3, "Score_Standardize":3, "Score_Sustain":3, "Findings":"", "Owner":"", "Actions":""}
        self.model.fives = pd.concat([self.model.fives, pd.DataFrame([row])], ignore_index=True)
        self._refresh_5s()

    def _5s_del(self):
        sel = self.gv_5s.selection()
        if not sel: return
        vals = [self.gv_5s.item(s)["values"][:2] for s in sel]  # (Area, Date as string)
        df = self.model.fives
        # Convert Date to string for comparison robustness
        def to_s(d): 
            try: return pd.to_datetime(d).strftime("%Y-%m-%d %H:%M")
            except: return str(d)
        mask = ~df.apply(lambda r: [r.get("Area",""), to_s(r.get("Date",""))] in [[v[0], str(v[1])] for v in vals], axis=1)
        self.model.fives = df[mask].reset_index(drop=True)
        self._refresh_5s()

    def _5s_plot(self):
        if self.model.fives.empty:
            messagebox.showinfo("5S","No audits."); return
        df = self.model.fives.copy().sort_values("Date")
        score = (df["Score_Sort"]+df["Score_SetInOrder"]+df["Score_Shine"]+df["Score_Standardize"]+df["Score_Sustain"])/5.0
        plt.figure()
        plt.plot(pd.to_datetime(df["Date"]), score, marker="o")
        plt.title("5S Average Score Trend")
        plt.ylabel("Score (1-5)")
        plt.tight_layout(); plt.show()

    def _refresh_5s(self):
        for i in self.gv_5s.get_children(): self.gv_5s.delete(i)
        for _, r in self.model.fives.iterrows():
            vals = [r.get(c,"") for c in self.gv_5s["columns"]]
            if vals[1]:
                try: vals[1] = pd.to_datetime(vals[1]).strftime("%Y-%m-%d %H:%M")
                except: pass
            self.gv_5s.insert("", "end", values=vals)

    # ---------- Yamazumi & Balance ----------
    def _build_yama(self):
        frm = ttk.Frame(self.tab_yama); frm.pack(fill=tk.X, padx=8, pady=8)
        ttk.Label(frm, text="Flow").grid(row=0, column=0, sticky="w")
        self.cb_y_flow = ttk.Combobox(frm, values=self.model.ft["Flow_ID"].tolist(), width=24); self.cb_y_flow.grid(row=0, column=1, padx=4)
        ttk.Button(frm, text="Plot Yamazumi", command=self._yama_plot).grid(row=0, column=2, padx=6)

    def _yama_plot(self):
        fid = self.cb_y_flow.get().strip()
        if not fid:
            messagebox.showinfo("Flow","Select a flow."); return
        fs = self.model.fs[self.model.fs["Flow_ID"]==fid].sort_values("Seq")
        if fs.empty:
            messagebox.showinfo("Flow","No steps in flow."); return
        lib = self.model.lib.set_index(["Process_ID","Step_Code"]) if not self.model.lib.empty else None
        names, cts = [], []
        for _, r in fs.iterrows():
            ct = safe_float(r.get("CT_s_override", np.nan))
            if np.isnan(ct) and lib is not None and (r["Process_ID"], r["Step_Code"]) in lib.index:
                ct = safe_float(lib.loc[(r["Process_ID"], r["Step_Code"])]["CT_s"], 0)
            names.append(r["Step_Name"]); cts.append(ct if not np.isnan(ct) else 0.0)
        plt.figure()
        plt.bar(names, cts)
        plt.title(f"Yamazumi — {fid}")
        plt.ylabel("Seconds per unit")
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout(); plt.show()

    # ---------- Kanban Sizing ----------
    def _build_kanban(self):
        frm = ttk.Frame(self.tab_kan); frm.pack(fill=tk.X, padx=8, pady=8)
        ttk.Label(frm, text="Item").grid(row=0, column=0, sticky="w")
        self.ent_item = ttk.Entry(frm, width=20); self.ent_item.grid(row=0, column=1, padx=4)
        ttk.Label(frm, text="Demand/day").grid(row=0, column=2, sticky="w")
        self.ent_k_dmd = ttk.Entry(frm, width=10); self.ent_k_dmd.insert(0,"100"); self.ent_k_dmd.grid(row=0, column=3, padx=4)
        ttk.Label(frm, text="Lead time (days)").grid(row=0, column=4, sticky="w")
        self.ent_k_lt = ttk.Entry(frm, width=8); self.ent_k_lt.insert(0,"5"); self.ent_k_lt.grid(row=0, column=5, padx=4)
        ttk.Label(frm, text="Safety factor").grid(row=0, column=6, sticky="w")
        self.ent_k_sf = ttk.Entry(frm, width=6); self.ent_k_sf.insert(0,"0.2"); self.ent_k_sf.grid(row=0, column=7, padx=4)
        ttk.Label(frm, text="Container size").grid(row=0, column=8, sticky="w")
        self.ent_k_cs = ttk.Entry(frm, width=8); self.ent_k_cs.insert(0,"50"); self.ent_k_cs.grid(row=0, column=9, padx=4)
        ttk.Button(frm, text="Compute Kanban", command=self._kanban_compute).grid(row=0, column=10, padx=6)

        self.lbl_k = ttk.Label(self.tab_kan, text="—"); self.lbl_k.pack(anchor="w", padx=8, pady=6)

    def _kanban_compute(self):
        item = self.ent_item.get().strip()
        d = safe_float(self.ent_k_dmd.get(), 0); lt = safe_float(self.ent_k_lt.get(), 0); sf = safe_float(self.ent_k_sf.get(), 0.2); cs = safe_float(self.ent_k_cs.get(), 1)
        # Kanban cards = ceil( (Demand/day * Lead_Time_days * (1+SF)) / Container_Size )
        cards = int(math.ceil((d * lt * (1+sf)) / max(cs,1)))
        reorder_point = cards * cs
        self.lbl_k.config(text=f"{item or 'Item'} → Cards: {cards}, Reorder Point: {reorder_point:.0f} units")
        row = {"Item": item, "Demand_per_day": d, "Lead_Time_days": lt, "Safety_Factor": sf, "Container_Size": cs, "Cards": cards, "Reorder_Point_units": reorder_point, "Notes": ""}
        self.model.kanban = pd.concat([self.model.kanban, pd.DataFrame([row])], ignore_index=True)
        self._save()

    # ---------- Exports ----------
    def _build_exports(self):
        frm = ttk.Frame(self.tab_export); frm.pack(fill=tk.X, padx=8, pady=8)
        ttk.Label(frm, text="Flow for Process Plan / Routing").grid(row=0, column=0, sticky="w")
        self.cb_ex_flow = ttk.Combobox(frm, values=self.model.ft["Flow_ID"].tolist(), width=24); self.cb_ex_flow.grid(row=0, column=1, padx=4)
        ttk.Button(frm, text="Export Process Plan (CSV)", command=self._export_plan).grid(row=0, column=2, padx=6)
        ttk.Button(frm, text="Export NetSuite Routing (CSV-ish)", command=self._export_netsuite).grid(row=0, column=3, padx=6)

    def _export_plan(self):
        fid = self.cb_ex_flow.get().strip()
        if not fid: 
            messagebox.showinfo("Flow","Select a flow."); return
        fs = self.model.fs[self.model.fs["Flow_ID"]==fid].sort_values("Seq")
        if fs.empty:
            messagebox.showinfo("Flow","No steps in flow."); return
        lib = self.model.lib.set_index(["Process_ID","Step_Code"]) if not self.model.lib.empty else None
        rows = []
        for _, r in fs.iterrows():
            pid, sc = r["Process_ID"], r["Step_Code"]
            wi = ""
            ct = r.get("CT_s_override", np.nan)
            setup = r.get("Setup_s", np.nan)
            role = r.get("Role", ""); mach = r.get("Machine","")
            if lib is not None and (pid, sc) in lib.index:
                lr = lib.loc[(pid,sc)]
                if pd.isna(ct): ct = lr.get("CT_s", np.nan)
                if pd.isna(setup): setup = lr.get("Setup_s", np.nan)
                if not role: role = lr.get("Role","")
                if not mach: mach = lr.get("Machine","")
            rows.append({
                "Seq": r["Seq"], "Process_ID": pid, "Step_Code": sc, "Step_Name": r["Step_Name"],
                "Role": role, "Machine": mach, "Setup_s": ct if not pd.isna(setup) else "", "Run_s_per_unit": ct if not pd.isna(ct) else "",
                "WI/Record": wi, "Notes": r.get("Notes","")
            })
        df = pd.DataFrame(rows)
        out = os.path.join(os.path.dirname(self.model.path), f"ProcessPlan_{fid}.csv")
        df.to_csv(out, index=False)
        messagebox.showinfo("Exported", f"Process plan saved:\n{out}")

    def _export_netsuite(self):
        fid = self.cb_ex_flow.get().strip()
        if not fid: 
            messagebox.showinfo("Flow","Select a flow."); return
        fs = self.model.fs[self.model.fs["Flow_ID"]==fid].sort_values("Seq")
        if fs.empty:
            messagebox.showinfo("Flow","No steps in flow."); return
        lib = self.model.lib.set_index(["Process_ID","Step_Code"]) if not self.model.lib.empty else None
        rows = []
        for _, r in fs.iterrows():
            pid, sc = r["Process_ID"], r["Step_Code"]
            ct = r.get("CT_s_override", np.nan)
            setup = r.get("Setup_s", 0)
            if lib is not None and (pid, sc) in lib.index:
                lr = lib.loc[(pid,sc)]
                if pd.isna(ct): ct = lr.get("CT_s", 0)
                if pd.isna(setup): setup = lr.get("Setup_s", 0)
            wc = r.get("Machine","") or r.get("Role","")
            rows.append({
                "Operation": r["Step_Name"],
                "WorkCenter": wc,
                "Seq": r["Seq"],
                "Setup_Time_sec": safe_float(setup,0),
                "Run_Time_sec_per_unit": safe_float(ct,0),
                "Yield": safe_float(r.get("Yield_override",1),1),
                "Notes": r.get("Notes","")
            })
        df = pd.DataFrame(rows)
        out = os.path.join(os.path.dirname(self.model.path), f"NetSuiteRouting_{fid}.csv")
        df.to_csv(out, index=False)
        messagebox.showinfo("Exported", f"Routing CSV saved:\n{out}")

    # ---------- Helpers ----------
    def _open_wb(self):
        p = filedialog.askopenfilename(title="Open Master SIPOC v0.4 workbook", filetypes=[("Excel","*.xlsx")])
        if not p: return
        self.model = Model(p)
        messagebox.showinfo("Opened", f"Loaded workbook:\n{p}")

    def _save(self):
        self.model.save()
        messagebox.showinfo("Saved", f"Workbook saved:\n{self.model.path}")

if __name__ == "__main__":
    App().mainloop()
