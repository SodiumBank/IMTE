
import os, uuid, math, datetime as dt, re
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

WORKBOOK = os.path.join(os.path.dirname(__file__), "Master_SIPOC_v0.5.xlsx")

def _norm_pid(x):
    if pd.isna(x): return ""
    return str(x).strip()

def _is_root_parent(pid, all_pids:set):
    pid = _norm_pid(pid)
    return (pid == "") or (pid not in all_pids)

class Model:
    def __init__(self, path=WORKBOOK):
        self.path = path
        self.load()
    def _get(self, xl, name, cols=None):
        if xl and name in xl.sheet_names:
            df = pd.read_excel(self.path, sheet_name=name)
        else:
            df = pd.DataFrame(columns=cols or [])
        # normalize common columns
        if name == "Registry":
            for col in ["Process_ID","Short_Code","Process_Name","Parent_ID","Level","Type","Owner_Role","Owner_Parent"]:
                if col not in df.columns: df[col] = "" if col not in ["Level"] else 0
            # clean up NaNs/strings
            df["Process_ID"] = df["Process_ID"].astype(str).str.strip()
            df["Parent_ID"] = df["Parent_ID"].astype(str).str.strip().replace({"nan":""})
            # coerce level to int
            try:
                df["Level"] = df["Level"].fillna(0).astype(int)
            except Exception:
                df["Level"] = 0
        return df
    def load(self):
        xl = pd.ExcelFile(self.path) if os.path.exists(self.path) else None
        self.registry = self._get(xl, "Registry", ["Process_ID","Short_Code","Process_Name","Parent_ID","Level","Type","Owner_Role","Owner_Parent"])
        self.sipoc = self._get(xl, "SIPOC_Lines", ["Element_ID","Process_ID","SIPOC_Element","Role_or_Entity","Description","Spec_or_IOW",
                              "Method_or_Tool","Primary_Records","Primary_KPI","Feedback_To","Linked_To_Element_ID"])
        self.links = self._get(xl, "Links", ["Output_Element_ID","Output_Process_ID","Consumes_Input_Element_ID","Input_Process_ID","Notes"])
        self.kpi = self._get(xl, "KPI_Actuals")
        self.ts  = self._get(xl, "Time_Studies")
        self.lib = self._get(xl, "Process_Library")
        self.ft  = self._get(xl, "Flow_Templates")
        self.fs  = self._get(xl, "Flow_Steps")
        self.cap = self._get(xl, "Capability_Matrix")
        self.cost= self._get(xl, "Cost_Rates", ["Type","Name","Rate_per_hour","Currency","Notes"])
        self.est = self._get(xl, "Estimations")
        self.rex = self._get(xl, "Routing_Exports")
        # ensure required columns exist
        if "Owner_Parent" not in self.registry.columns:
            self.registry["Owner_Parent"] = ""

    def save(self):
        with pd.ExcelWriter(self.path, engine="openpyxl", mode="w") as w:
            self.registry.to_excel(w, index=False, sheet_name="Registry")
            self.sipoc.to_excel(w, index=False, sheet_name="SIPOC_Lines")
            self.links.to_excel(w, index=False, sheet_name="Links")
            if not self.kpi.empty: self.kpi.to_excel(w, index=False, sheet_name="KPI_Actuals")
            if not self.ts.empty: self.ts.to_excel(w, index=False, sheet_name="Time_Studies")
            self.lib.to_excel(w, index=False, sheet_name="Process_Library")
            self.ft.to_excel(w, index=False, sheet_name="Flow_Templates")
            self.fs.to_excel(w, index=False, sheet_name="Flow_Steps")
            self.cap.to_excel(w, index=False, sheet_name="Capability_Matrix")
            self.cost.to_excel(w, index=False, sheet_name="Cost_Rates")
            self.est.to_excel(w, index=False, sheet_name="Estimations")
            self.rex.to_excel(w, index=False, sheet_name="Routing_Exports")

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SIPOC Studio Plus — Tree • Library • Flows • Estimator")
        self.geometry("1400x860")
        self.model = Model(WORKBOOK)
        self._seed_registry_if_empty()
        self._build_ui()

    # ---------- ID derivation helpers ----------
    def _derive_root_id(self):
        df = self.model.registry
        pids = df["Process_ID"].dropna().astype(str)
        nums = []
        for pid in pids:
            m = re.match(r"^P(\d{3,})$", pid)  # only pure roots count
            if m: nums.append(int(m.group(1)))
        nxt = (max(nums) + 1) if nums else 1
        return f"P{nxt:03d}"

    def _derive_child_id(self, parent_id):
        df = self.model.registry
        parent_id = _norm_pid(parent_id)
        prefix = parent_id + "."
        # find existing immediate children segments
        segs = []
        for pid in df["Process_ID"].dropna().astype(str):
            if pid.startswith(prefix):
                rest = pid[len(prefix):]
                seg = rest.split(".")[0]
                if seg.isdigit():
                    segs.append(int(seg))
        nxt = (max(segs) + 1) if segs else 1
        return f"{parent_id}.{nxt:02d}"

    def _owner_choices(self):
        df = self.model.registry
        roles = sorted(set([r for r in df["Owner_Role"].fillna("").astype(str).tolist() if r.strip()]), key=str.lower)
        return roles + ["[ Add new owner… ]"]

    def _seed_registry_if_empty(self):
        df = self.model.registry
        if df is None or df.empty:
            rows = [
                {"Process_ID":"P000","Short_Code":"PRGM","Process_Name":"Program / Job Lifecycle","Parent_ID":"","Level":0,"Type":"Administrative","Owner_Role":"Program Mgr","Owner_Parent":""},
                {"Process_ID":"P010","Short_Code":"PLAN","Process_Name":"Planning & Document Control","Parent_ID":"P000","Level":1,"Type":"Administrative","Owner_Role":"ME/Doc Control","Owner_Parent":"Program Mgr"},
                {"Process_ID":"P020","Short_Code":"PUR","Process_Name":"Purchasing","Parent_ID":"P000","Level":1,"Type":"Administrative","Owner_Role":"Supply Chain","Owner_Parent":"Program Mgr"},
                {"Process_ID":"P030","Short_Code":"KIT","Process_Name":"Kitting","Parent_ID":"P000","Level":1,"Type":"Operational","Owner_Role":"Materials","Owner_Parent":"Program Mgr"},
                {"Process_ID":"P040","Short_Code":"MFG","Process_Name":"Manufacturing Execution","Parent_ID":"P000","Level":1,"Type":"Operational","Owner_Role":"Manufacturing","Owner_Parent":"Program Mgr"},
                {"Process_ID":"P050","Short_Code":"SMT","Process_Name":"SMT Assembly","Parent_ID":"P040","Level":2,"Type":"Operational","Owner_Role":"SMT Lead","Owner_Parent":"Manufacturing"},
                {"Process_ID":"P060","Short_Code":"XRY","Process_Name":"X-ray Inspection","Parent_ID":"P040","Level":2,"Type":"Quality","Owner_Role":"Quality","Owner_Parent":"Manufacturing"},
                {"Process_ID":"P070","Short_Code":"THT","Process_Name":"Through-Hole & Hand Solder","Parent_ID":"P040","Level":2,"Type":"Operational","Owner_Role":"Assembly Lead","Owner_Parent":"Manufacturing"},
                {"Process_ID":"P080","Short_Code":"TEST","Process_Name":"Functional Test","Parent_ID":"P040","Level":2,"Type":"Operational","Owner_Role":"Test Eng","Owner_Parent":"Manufacturing"},
                {"Process_ID":"P120","Short_Code":"SHIP","Process_Name":"Pack & Ship","Parent_ID":"P000","Level":1,"Type":"Administrative","Owner_Role":"Shipping","Owner_Parent":"Program Mgr"},
                {"Process_ID":"P900","Short_Code":"ECO","Process_Name":"Engineering Change Order","Parent_ID":"P010","Level":2,"Type":"Administrative","Owner_Role":"Doc Control","Owner_Parent":"ME/Doc Control"},
            ]
            self.model.registry = pd.DataFrame(rows)

    def _build_ui(self):
        men = tk.Menu(self); self.config(menu=men)
        fm = tk.Menu(men, tearoff=0)
        fm.add_command(label="Open Workbook…", command=self._open_wb)
        fm.add_command(label="Save", command=self._save)
        fm.add_separator()
        fm.add_command(label="Exit", command=self.destroy)
        men.add_cascade(label="File", menu=fm)

        self.nb = ttk.Notebook(self); self.nb.pack(fill=tk.BOTH, expand=True)
        self.tab_tree = ttk.Frame(self.nb); self.nb.add(self.tab_tree, text="Process Tree")
        self.tab_raci = ttk.Frame(self.nb); self.nb.add(self.tab_raci, text="RACI Map")
        self.tab_lib = ttk.Frame(self.nb); self.nb.add(self.tab_lib, text="Process Library")
        self.tab_flow = ttk.Frame(self.nb); self.nb.add(self.tab_flow, text="Flow Builder")
        self.tab_est = ttk.Frame(self.nb); self.nb.add(self.tab_est, text="Estimator")
        self.tab_cap = ttk.Frame(self.nb); self.nb.add(self.tab_cap, text="Capabilities")

        self._build_tree(); self._build_raci(); self._build_lib(); self._build_flow(); self._build_est(); self._build_cap()

    # ---------- Process Tree ----------
    def _elem_label(self, eid):
        df = self.model.sipoc
        if df.empty: 
            return eid
        row = df[df["Element_ID"]==eid]
        if row.empty:
            return eid
        r = row.iloc[0]
        desc = str(r.get("Description","")).strip() or str(r.get("Role_or_Entity",""))
        pid = str(r.get("Process_ID",""))
        return f"{desc} [{pid}:{eid}]"

    def _build_tree(self):
        top = ttk.Frame(self.tab_tree); top.pack(fill=tk.X, padx=8, pady=6)
        ttk.Button(top, text="Add Root", command=self._tree_add_root).pack(side=tk.LEFT)
        ttk.Button(top, text="Add Child (derive ID)", command=self._tree_add_child).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Delete", command=self._tree_delete).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Export Tree (CSV)", command=self._tree_export).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Save", command=self._save).pack(side=tk.RIGHT)

        mid = ttk.Frame(self.tab_tree); mid.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)
        left = ttk.Frame(mid, width=520); left.pack(side=tk.LEFT, fill=tk.Y)
        right = ttk.Frame(mid); right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        cols = ["Process_ID","Short_Code","Type","Owner_Role"]
        self.gv_tree = ttk.Treeview(left, columns=cols, show="tree headings", height=24)
        for c in cols: self.gv_tree.heading(c, text=c); self.gv_tree.column(c, width=140, anchor="w")
        self.gv_tree.pack(fill=tk.BOTH, expand=True)

        self.gv_tree.bind("<<TreeviewSelect>>", lambda e: self._tree_load_details())

        # Details panel (Process_ID + Level are read-only/derived)
        frm = ttk.LabelFrame(right, text="Details"); frm.pack(fill=tk.X, padx=6, pady=6)
        self.var_pid = tk.StringVar(); self.var_sc = tk.StringVar(); self.var_name = tk.StringVar()
        self.var_parent = tk.StringVar(); self.var_level = tk.StringVar(); self.var_type = tk.StringVar()
        self.var_owner = tk.StringVar(); self.var_owner_parent = tk.StringVar()

        r = 0
        ttk.Label(frm, text="Process_ID (derived)").grid(row=r, column=0, sticky="w"); 
        self.lbl_pid = ttk.Label(frm, textvariable=self.var_pid); self.lbl_pid.grid(row=r, column=1, sticky="w", padx=4)
        ttk.Label(frm, text="Short_Code").grid(row=r, column=2, sticky="w"); ttk.Entry(frm, textvariable=self.var_sc, width=18).grid(row=r, column=3, sticky="w", padx=4)
        r+=1
        ttk.Label(frm, text="Process_Name").grid(row=r, column=0, sticky="w"); ttk.Entry(frm, textvariable=self.var_name, width=48).grid(row=r, column=1, columnspan=3, sticky="w", padx=4)
        r+=1
        ttk.Label(frm, text="Parent_ID").grid(row=r, column=0, sticky="w"); 
        self.cb_parent = ttk.Combobox(frm, textvariable=self.var_parent, width=24, state="readonly")
        self.cb_parent.grid(row=r, column=1, sticky="w", padx=4)
        self.cb_parent.bind("<<ComboboxSelected>>", lambda e: self._on_parent_change())
        ttk.Label(frm, text="Level (auto)").grid(row=r, column=2, sticky="w"); 
        ttk.Label(frm, textvariable=self.var_level).grid(row=r, column=3, sticky="w", padx=4)
        r+=1
        ttk.Label(frm, text="Type").grid(row=r, column=0, sticky="w"); 
        self.cb_type = ttk.Combobox(frm, textvariable=self.var_type, width=16, values=["Operational","Administrative","Support","Quality","Supply Chain","Documentation"], state="readonly")
        self.cb_type.grid(row=r, column=1, sticky="w", padx=4)
        ttk.Label(frm, text="Owner_Role").grid(row=r, column=2, sticky="w")
        self.cb_owner = ttk.Combobox(frm, textvariable=self.var_owner, width=22, state="readonly")
        self.cb_owner.grid(row=r, column=3, sticky="w", padx=4)
        self.cb_owner.bind("<<ComboboxSelected>>", lambda e: self._on_owner_selected())
        r+=1
        ttk.Label(frm, text="Owner_Parent").grid(row=r, column=0, sticky="w")
        self.cb_owner_parent = ttk.Combobox(frm, textvariable=self.var_owner_parent, width=22, state="readonly")
        self.cb_owner_parent.grid(row=r, column=1, sticky="w", padx=4)

        ttk.Button(frm, text="Apply Changes", command=self._tree_apply).grid(row=r, column=2, pady=6)
        ttk.Button(frm, text="New SIPOC Element", command=self._add_sipoc_element).grid(row=r, column=3, pady=6)

        # SIPOC summary
        sf = ttk.LabelFrame(right, text="SIPOC Summary & Links"); sf.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        ttk.Label(sf, text="S/I/P/O/C counts for selected process").pack(anchor="w")
        self.lbl_sipoc = ttk.Label(sf, text="—"); self.lbl_sipoc.pack(anchor="w", pady=4)
        # Elements grid
        ttk.Label(sf, text="Elements (for selected process)").pack(anchor="w")
        self.gv_sipoc = ttk.Treeview(sf, columns=["Kind","Element_ID","Description","Role","Spec/IOW"], show="headings", height=6)
        for c,w in zip(["Kind","Element_ID","Description","Role","Spec/IOW"], [60,120,260,140,200]):
            self.gv_sipoc.heading(c, text=c); self.gv_sipoc.column(c, width=w, anchor="w")
        self.gv_sipoc.pack(fill=tk.X, padx=0, pady=4)
        # Links grid
        ttk.Label(sf, text="Linked Outputs/Inputs").pack(anchor="w")
        self.gv_links = ttk.Treeview(sf, columns=["Direction","From","To","Notes"], show="headings", height=8)
        for c,w in zip(["Direction","From","To","Notes"], [80,300,300,200]):
            self.gv_links.heading(c, text=c); self.gv_links.column(c, width=w, anchor="w")
        self.gv_links.pack(fill=tk.BOTH, expand=True)

        self._refresh_tree()

    def _recompute_level(self, parent_id):
        if not parent_id:
            return 0
        # level is parent's level + 1; if not found, fallback to dot depth
        df = self.model.registry
        prow = df[df["Process_ID"]==parent_id]
        if not prow.empty:
            try:
                return int(prow.iloc[0].get("Level",0)) + 1
            except Exception:
                pass
        return parent_id.count(".") + 1

    def _refresh_tree(self):
        # populate parent/owner combos
        parents = [""] + self.model.registry["Process_ID"].astype(str).tolist()
        self.cb_parent["values"] = parents
        owners = self._owner_choices()
        self.cb_owner["values"] = owners
        self.cb_owner_parent["values"] = [""] + [o for o in owners if not o.startswith("[")]
        # build tree structure robustly
        for i in self.gv_tree.get_children(): self.gv_tree.delete(i)
        df = self.model.registry.copy()
        if df.empty:
            return
        df["Process_ID"] = df["Process_ID"].astype(str).str.strip()
        df["Parent_ID"] = df["Parent_ID"].astype(str).str.strip().replace({"nan":""})
        all_pids = set(df["Process_ID"].tolist())

        children = {}
        for _, r in df.iterrows():
            p = _norm_pid(r.get("Parent_ID",""))
            children.setdefault(p, []).append(r)

        # roots: Parent_ID blank or not found in set
        roots = []
        for _, r in df.iterrows():
            if _is_root_parent(r.get("Parent_ID",""), all_pids):
                roots.append(r)

        def sort_key(r):
            return (int(r.get("Level",0)) if not pd.isna(r.get("Level",0)) else 0, str(r.get("Short_Code","")), str(r.get("Process_Name","")))

        def add_branch(rows, parent_node=None):
            for r in sorted(rows, key=sort_key):
                text = f"{r.get('Process_Name','')}"
                vals = [r.get('Process_ID',''), r.get('Short_Code',''), r.get('Type',''), r.get('Owner_Role','')]
                iid = r.get("Process_ID","")
                if not iid: 
                    continue
                self.gv_tree.insert(parent_node or "", "end", text=text, values=vals, iid=iid)
                kids = children.get(r.get("Process_ID",""), [])
                if kids:
                    add_branch(kids, iid)

        add_branch(roots, None)
        # expand first level
        for root in self.gv_tree.get_children():
            self.gv_tree.item(root, open=True)

    def _tree_selection_pid(self):
        sel = self.gv_tree.selection()
        if not sel: return None
        return sel[0]

    def _tree_load_details(self):
        pid = self._tree_selection_pid()
        if not pid: return
        r = self.model.registry[self.model.registry["Process_ID"]==pid]
        if r.empty: return
        r = r.iloc[0]
        self.var_pid.set(str(r.get("Process_ID",""))); self.var_sc.set(str(r.get("Short_Code",""))); self.var_name.set(str(r.get("Process_Name","")))
        self.var_parent.set(str(r.get("Parent_ID",""))); self.var_level.set(str(r.get("Level",""))); self.var_type.set(str(r.get("Type","")))
        self.var_owner.set(str(r.get("Owner_Role",""))); self.var_owner_parent.set(str(r.get("Owner_Parent","")))
        # SIPOC summary
        s = self.model.sipoc[self.model.sipoc["Process_ID"]==pid]
        counts = s["SIPOC_Element"].value_counts().to_dict() if not s.empty else {}
        summary = " ".join([f"{k}:{counts.get(k,0)}" for k in ["S","I","P","O","C"]])
        self.lbl_sipoc.config(text=summary or "S:0 I:0 P:0 O:0 C:0")
        # Links for this process
        for i in self.gv_links.get_children(): self.gv_links.delete(i)
        ln = self.model.links
        if not ln.empty:
            outs = ln[ln["Output_Process_ID"]==pid]
            ins = ln[ln["Input_Process_ID"]==pid]
            for _, rr in outs.iterrows():
                self.gv_links.insert("", "end", values=["Output", rr["Output_Element_ID"], rr["Consumes_Input_Element_ID"], rr.get("Notes","")])
            for _, rr in ins.iterrows():
                self.gv_links.insert("", "end", values=["Input", rr["Output_Element_ID"], rr["Consumes_Input_Element_ID"], rr.get("Notes","")])

    def _tree_add_root(self):
        pid = self._derive_root_id()
        row = {"Process_ID":pid,"Short_Code":"","Process_Name":"New Root Process","Parent_ID":"","Level":0,"Type":"Administrative","Owner_Role":"","Owner_Parent":""}
        self.model.registry = pd.concat([self.model.registry, pd.DataFrame([row])], ignore_index=True)
        self._refresh_tree()
        self.gv_tree.selection_set(pid); self._tree_load_details()

    def _tree_add_child(self):
        parent = self._tree_selection_pid()
        if not parent:
            messagebox.showinfo("Select","Select a parent in the tree first."); return
        child_pid = self._derive_child_id(parent)
        level = self._recompute_level(parent)
        row = {"Process_ID":child_pid,"Short_Code":"","Process_Name":"New Child Process","Parent_ID":parent,"Level":level,"Type":"Operational","Owner_Role":"","Owner_Parent":""}
        self.model.registry = pd.concat([self.model.registry, pd.DataFrame([row])], ignore_index=True)
        self._refresh_tree()
        self.gv_tree.selection_set(child_pid); self._tree_load_details()

    def _tree_delete(self):
        pid = self._tree_selection_pid()
        if not pid: return
        # ensure no children
        if (self.model.registry["Parent_ID"]==pid).any():
            messagebox.showwarning("Has children","Delete or re-parent children first."); return
        self.model.registry = self.model.registry[self.model.registry["Process_ID"]!=pid].reset_index(drop=True)
        self._refresh_tree()

    def _on_parent_change(self):
        # recompute derived PID & level when parent changes
        parent = self.var_parent.get().strip()
        cur_pid = self.var_pid.get().strip()
        # if current is empty or doesn't follow parent prefix, derive a new one
        if (not cur_pid) or (parent and not cur_pid.startswith(parent + ".")):
            new_pid = self._derive_child_id(parent) if parent else self._derive_root_id()
            self.var_pid.set(new_pid)
        self.var_level.set(str(self._recompute_level(parent)))

    def _on_owner_selected(self):
        choice = self.cb_owner.get()
        if choice == "[ Add new owner… ]":
            new_owner = simpledialog.askstring("New Owner", "Enter new owner/role name:")
            if not new_owner: 
                self.var_owner.set("")
                return
            # parent owner (org chart) optional
            parent_owner = simpledialog.askstring("Owner Parent (optional)", "Enter parent owner (or leave blank):")
            self.var_owner.set(new_owner)
            self.var_owner_parent.set(parent_owner or "")
            # update choices
            self._refresh_tree()

    def _tree_apply(self):
        pid = self.var_pid.get().strip()
        if not pid:
            messagebox.showwarning("Process_ID","Process_ID required."); return
        # Parent & Level are derived
        parent = self.var_parent.get().strip()
        level = self._recompute_level(parent)
        row = {"Process_ID":pid,
               "Short_Code":self.var_sc.get().strip(),
               "Process_Name":self.var_name.get().strip() or "Unnamed",
               "Parent_ID":parent,
               "Level":level,
               "Type":self.var_type.get().strip() or "Operational",
               "Owner_Role":self.var_owner.get().strip(),
               "Owner_Parent":self.var_owner_parent.get().strip() }
        df = self.model.registry
        idx = df[df["Process_ID"]==pid].index
        if len(idx)==0:
            self.model.registry = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        else:
            for k,v in row.items(): self.model.registry.loc[idx, k] = v
        self._refresh_tree()
        messagebox.showinfo("Saved", f"Applied changes to {pid}")

    def _add_sipoc_element(self):
        pid = self._tree_selection_pid()
        if not pid: 
            messagebox.showinfo("Select","Select a process first."); return
        # Create a minimal SIPOC element popup
        win = tk.Toplevel(self); win.title("New SIPOC Element"); win.geometry("420x260")
        var_kind = tk.StringVar(value="I")
        var_role = tk.StringVar(); var_desc = tk.StringVar()
        ttk.Label(win, text="SIPOC Element (S/I/P/O/C)").pack(anchor="w", padx=8, pady=4)
        ttk.Combobox(win, textvariable=var_kind, values=["S","I","P","O","C"], width=8, state="readonly").pack(anchor="w", padx=8)
        ttk.Label(win, text="Role/Entity").pack(anchor="w", padx=8)
        ttk.Entry(win, textvariable=var_role, width=40).pack(anchor="w", padx=8)
        ttk.Label(win, text="Description").pack(anchor="w", padx=8)
        ttk.Entry(win, textvariable=var_desc, width=40).pack(anchor="w", padx=8)
        def add_line():
            eid = (var_kind.get() or "X") + "-" + uuid.uuid4().hex[:6].upper()
            row = {"Element_ID":eid,"Process_ID":pid,"SIPOC_Element":var_kind.get(),"Role_or_Entity":var_role.get(),"Description":var_desc.get(),"Spec_or_IOW":"","Method_or_Tool":"","Primary_Records":"","Primary_KPI":"","Feedback_To":"","Linked_To_Element_ID":""}
            self.model.sipoc = pd.concat([self.model.sipoc, pd.DataFrame([row])], ignore_index=True)
            self._tree_load_details(); win.destroy()
        ttk.Button(win, text="Add", command=add_line).pack(pady=8)

    def _tree_export(self):
        # export registry tree to CSV (flattened with parent chain)
        df = self.model.registry.copy()
        outp = os.path.join(os.path.dirname(self.model.path), "ProcessTree_Export.csv")
        df.to_csv(outp, index=False)
        messagebox.showinfo("Exported", f"Saved: {outp}")

    # ---------- RACI Map ----------
    def _build_raci(self):
        top = ttk.Frame(self.tab_raci); top.pack(fill=tk.X, padx=8, pady=6)
        ttk.Button(top, text="Refresh", command=self._refresh_raci).pack(side=tk.LEFT)
        mid = ttk.Frame(self.tab_raci); mid.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)
        cols = ["Role/Owner","Process_ID","Short_Code","Process_Name","Type","Level"]
        self.gv_raci = ttk.Treeview(mid, columns=cols, show="tree headings")
        for c in cols: self.gv_raci.heading(c, text=c); self.gv_raci.column(c, width=160, anchor="w")
        self.gv_raci.pack(fill=tk.BOTH, expand=True)
        self._refresh_raci()

    def _refresh_raci(self):
        for i in self.gv_raci.get_children(): self.gv_raci.delete(i)
        df = self.model.registry.copy()
        if df.empty: return
        # group by Owner_Role
        roles = sorted(df["Owner_Role"].fillna("").unique().tolist(), key=lambda x: (x=="", x))
        for role in roles:
            rnode = self.gv_raci.insert("", "end", text=(role or "(Unassigned)"), values=[role,"","","","", ""])
            sub = df[df["Owner_Role"]==role].sort_values(["Level","Short_Code","Process_Name"])
            for _, row in sub.iterrows():
                vals = [role, row.get("Process_ID",""), row.get("Short_Code",""), row.get("Process_Name",""), row.get("Type",""), row.get("Level","")]
                self.gv_raci.insert(rnode, "end", text=row.get("Process_Name",""), values=vals)
            self.gv_raci.item(rnode, open=True)

    # ---------- Process Library & others (unchanged) ----------
    def _build_lib(self):
        top = ttk.Frame(self.tab_lib); top.pack(fill=tk.X, padx=8, pady=6)
        ttk.Button(top, text="Add Row", command=self._lib_add).pack(side=tk.LEFT)
        ttk.Button(top, text="Delete Selected", command=self._lib_del).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Save", command=self._save).pack(side=tk.RIGHT)

        cols = ["Process_ID","Step_Code","Step_Name","Default_Cell","Role","Machine","CT_s","VA_NVA","Yield","Setup_s","Batch_Size","Notes"]
        self.gv_lib = ttk.Treeview(self.tab_lib, columns=cols, show="headings")
        for c in cols: self.gv_lib.heading(c, text=c); self.gv_lib.column(c, width=120, anchor="w")
        self.gv_lib.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)
        self._refresh_lib()

    def _refresh_lib(self):
        for i in self.gv_lib.get_children(): self.gv_lib.delete(i)
        for _, r in self.model.lib.iterrows():
            self.gv_lib.insert("", "end", values=[r.get(c,"") for c in self.gv_lib["columns"]])

    def _lib_add(self):
        self.model.lib = pd.concat([self.model.lib, pd.DataFrame([{
            "Process_ID":"","Step_Code":"","Step_Name":"","Default_Cell":"","Role":"","Machine":"",
            "CT_s":None,"VA_NVA":"","Yield":1.0,"Setup_s":0,"Batch_Size":1,"Notes":""
        }])], ignore_index=True)
        self._refresh_lib()

    def _lib_del(self):
        sel = self.gv_lib.selection()
        if not sel: return
        keys = [tuple(self.gv_lib.item(s)["values"][:2]) for s in sel]
        df = self.model.lib
        mask = ~df.apply(lambda r: (r["Process_ID"], r["Step_Code"]) in keys, axis=1)
        self.model.lib = df[mask].reset_index(drop=True)
        self._refresh_lib()

    # ---------- Flow Builder ----------
    def _build_flow(self):
        top = ttk.Frame(self.tab_flow); top.pack(fill=tk.X, padx=8, pady=6)
        ttk.Button(top, text="New Flow", command=self._new_flow).pack(side=tk.LEFT)
        ttk.Button(top, text="Delete Flow", command=self._del_flow).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Add Step from Library", command=self._add_step_from_lib).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Delete Step", command=self._del_flow_step).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Save", command=self._save).pack(side=tk.RIGHT)

        mid = ttk.Frame(self.tab_flow); mid.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)
        left = ttk.Frame(mid, width=360); left.pack(side=tk.LEFT, fill=tk.Y)
        right = ttk.Frame(mid); right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        ttk.Label(left, text="Flow Templates").pack(anchor="w")
        self.gv_ft = ttk.Treeview(left, columns=["Flow_Name","Use_Case","Default_Qty"], show="headings", height=18)
        for c in ["Flow_Name","Use_Case","Default_Qty"]:
            self.gv_ft.heading(c, text=c); self.gv_ft.column(c, width=120, anchor="w")
        self.gv_ft.pack(fill=tk.BOTH, expand=True)
        self.gv_ft.bind("<<TreeviewSelect>>", lambda e: self._load_flow())

        ttk.Label(right, text="Flow Steps").pack(anchor="w")
        cols = ["Seq","Process_ID","Step_Code","Step_Name","Qty_Factor","Setup_s","CT_s_override","Yield_override","Role","Machine","Notes"]
        self.gv_fs = ttk.Treeview(right, columns=cols, show="headings")
        for c in cols: self.gv_fs.heading(c, text=c); self.gv_fs.column(c, width=110, anchor="w")
        self.gv_fs.pack(fill=tk.BOTH, expand=True)
        self._refresh_ft(); self._refresh_fs(None)

    def _refresh_ft(self):
        for i in self.gv_ft.get_children(): self.gv_ft.delete(i)
        for _, r in self.model.ft.iterrows():
            self.gv_ft.insert("", "end", iid=r["Flow_ID"], values=[r["Flow_Name"], r.get("Use_Case",""), r.get("Default_Qty","")])

    def _load_flow(self):
        sel = self.gv_ft.selection()
        if not sel: return
        fid = sel[0]
        self._refresh_fs(fid)

    def _refresh_fs(self, fid):
        for i in self.gv_fs.get_children(): self.gv_fs.delete(i)
        df = self.model.fs if fid is None else self.model.fs[self.model.fs["Flow_ID"]==fid].sort_values("Seq")
        for _, r in df.iterrows():
            self.gv_fs.insert("", "end", values=[r.get(c,"") for c in self.gv_fs["columns"]])

    def _new_flow(self):
        fid = "FLOW_" + uuid.uuid4().hex[:6].upper()
        row = {"Flow_ID":fid, "Flow_Name":"New Flow", "Use_Case":"", "Default_Qty":1, "Notes":""}
        self.model.ft = pd.concat([self.model.ft, pd.DataFrame([row])], ignore_index=True)
        self._refresh_ft()

    def _del_flow(self):
        sel = self.gv_ft.selection()
        if not sel: return
        fid = sel[0]
        self.model.ft = self.model.ft[self.model.ft["Flow_ID"]!=fid]
        self.model.fs = self.model.fs[self.model.fs["Flow_ID"]!=fid]
        self._refresh_ft(); self._refresh_fs(None)

    def _add_step_from_lib(self):
        sel = self.gv_ft.selection()
        if not sel: 
            messagebox.showinfo("Select flow","Select a flow first."); return
        fid = sel[0]
        win = tk.Toplevel(self); win.title("Choose Library Step"); win.geometry("800x400")
        cols = ["Process_ID","Step_Code","Step_Name","Default_Cell","Role","Machine","CT_s","Yield","Setup_s"]
        tv = ttk.Treeview(win, columns=cols, show="headings")
        for c in cols: tv.heading(c, text=c); tv.column(c, width=100, anchor="w")
        tv.pack(fill=tk.BOTH, expand=True)
        for _, r in self.model.lib.iterrows():
            tv.insert("", "end", values=[r.get(c,"") for c in cols])
        def take():
            sel2 = tv.selection()
            if not sel2: return
            vals = tv.item(sel2[0])["values"]
            pid, sc, sname, cell, role, mach, ct, yld, setup = vals
            seq = 10 if self.model.fs[self.model.fs["Flow_ID"]==fid].empty else int(self.model.fs[self.model.fs["Flow_ID"]==fid]["Seq"].max())+10
            row = {"Flow_ID":fid,"Seq":seq,"Process_ID":pid,"Step_Code":sc,"Step_Name":sname,"Qty_Factor":1,"Setup_s":setup,"CT_s_override":ct,"Yield_override":yld,"Role":role,"Machine":mach,"Notes":""}
            self.model.fs = pd.concat([self.model.fs, pd.DataFrame([row])], ignore_index=True)
            self._refresh_fs(fid); win.destroy()
        ttk.Button(win, text="Add Step", command=take).pack(pady=6)

    def _del_flow_step(self):
        sel = self.gv_ft.selection()
        if not sel: return
        fid = sel[0]
        sel2 = self.gv_fs.selection()
        if not sel2: return
        seqs = [self.gv_fs.item(s)["values"][0] for s in sel2]
        df = self.model.fs
        self.model.fs = df[~((df["Flow_ID"]==fid) & (df["Seq"].isin(seqs)))]
        self._refresh_fs(fid)

    # ---------- Estimator ----------
    def _build_est(self):
        frm = ttk.Frame(self.tab_est); frm.pack(fill=tk.X, padx=8, pady=6)
        ttk.Label(frm, text="Flow").grid(row=0, column=0, sticky="w")
        self.cb_flow = ttk.Combobox(frm, values=self.model.ft["Flow_ID"].tolist(), width=24); self.cb_flow.grid(row=0, column=1, sticky="w", padx=4)
        ttk.Label(frm, text="Qty").grid(row=0, column=2, sticky="w"); self.ent_qty = ttk.Entry(frm, width=10); self.ent_qty.insert(0,"100"); self.ent_qty.grid(row=0, column=3, sticky="w", padx=4)
        ttk.Label(frm, text="Use Time Study:").grid(row=0, column=4, sticky="w")
        self.cb_ts = ttk.Combobox(frm, values=["None","Median","P95"], width=10); self.cb_ts.set("Median"); self.cb_ts.grid(row=0, column=5, sticky="w", padx=4)
        ttk.Label(frm, text="OEE factor").grid(row=0, column=6, sticky="w"); self.ent_oee = ttk.Entry(frm, width=6); self.ent_oee.insert(0,"0.80"); self.ent_oee.grid(row=0, column=7, sticky="w", padx=4)
        ttk.Button(frm, text="Estimate", command=self._estimate).grid(row=0, column=8, padx=8)
        ttk.Button(frm, text="Export Routing", command=self._export_routing).grid(row=0, column=9)

        cols = ["Seq","Step_Name","Role","Machine","Setup_s","CT_s","Yield","Qty_Factor","Hours"]
        self.gv_est = ttk.Treeview(self.tab_est, columns=cols, show="headings")
        for c in cols: self.gv_est.heading(c, text=c); self.gv_est.column(c, width=110, anchor="w")
        self.gv_est.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)

        bottom = ttk.Frame(self.tab_est); bottom.pack(fill=tk.X, padx=8, pady=6)
        self.lbl_tot = ttk.Label(bottom, text="—"); self.lbl_tot.pack(side=tk.LEFT)
        ttk.Button(bottom, text="Plot Time by Step", command=self._plot_time).pack(side=tk.RIGHT)

        crf = ttk.LabelFrame(self.tab_est, text="Cost Rates"); crf.pack(fill=tk.X, padx=8, pady=6)
        ttk.Button(crf, text="Add Rate", command=self._rate_add).pack(side=tk.LEFT)
        ttk.Button(crf, text="Delete Selected", command=self._rate_del).pack(side=tk.LEFT, padx=6)
        self.gv_rate = ttk.Treeview(crf, columns=["Type","Name","Rate_per_hour","Currency","Notes"], show="headings", height=6)
        for c in ["Type","Name","Rate_per_hour","Currency","Notes"]:
            self.gv_rate.heading(c, text=c); self.gv_rate.column(c, width=120, anchor="w")
        self.gv_rate.pack(fill=tk.X, padx=8, pady=6)
        self._refresh_rates()

    def _refresh_rates(self):
        for i in self.gv_rate.get_children(): self.gv_rate.delete(i)
        for _, r in self.model.cost.iterrows():
            self.gv_rate.insert("", "end", values=[r.get(c,"") for c in self.gv_rate["columns"]])

    def _rate_add(self):
        self.model.cost = pd.concat([self.model.cost, pd.DataFrame([{"Type":"Role","Name":"Assembler","Rate_per_hour":25,"Currency":"USD","Notes":""}])], ignore_index=True)
        self._refresh_rates()

    def _rate_del(self):
        sel = self.gv_rate.selection()
        if not sel: return
        ids = [self.gv_rate.item(s)["values"][:2] for s in sel]
        df = self.model.cost
        mask = ~df.apply(lambda r: [r["Type"], r["Name"]] in ids, axis=1)
        self.model.cost = df[mask].reset_index(drop=True)
        self._refresh_rates()

    def _estimate(self):
        fid = self.cb_flow.get().strip()
        if not fid:
            messagebox.showinfo("Select flow","Pick a Flow ID."); return
        try:
            qty = int(self.ent_qty.get())
        except:
            messagebox.showwarning("Qty","Enter numeric quantity."); return
        use_ts = self.cb_ts.get()
        try:
            oee = float(self.ent_oee.get())
        except:
            oee = 1.0

        df = self.model.fs[self.model.fs["Flow_ID"]==fid].sort_values("Seq").copy()
        lib = self.model.lib.set_index(["Process_ID","Step_Code"]) if not self.model.lib.empty else None

        ts = self.model.ts.copy()
        ts_med = None
        if not ts.empty and use_ts != "None":
            ts_med = ts.groupby(["Process_ID","Element_ID","Step_Name"])["Duration_s"].agg(["median","quantile"]).reset_index()
            if use_ts=="P95":
                ts_med["p95"] = ts.groupby(["Process_ID","Element_ID","Step_Name"])["Duration_s"].quantile(0.95).values

        role_rate = {r["Name"]: float(r["Rate_per_hour"]) for _, r in self.model.cost[self.model.cost["Type"]=="Role"].iterrows()}
        mach_rate = {r["Name"]: float(r["Rate_per_hour"]) for _, r in self.model.cost[self.model.cost["Type"]=="Machine"].iterrows()}
        overhead = sum([float(r["Rate_per_hour"]) for _, r in self.model.cost[self.model.cost["Type"]=="Overhead"].iterrows()]) if "Type" in self.model.cost else 0.0

        results = []
        total_hours = 0.0
        for _, r in df.iterrows():
            pid = r["Process_ID"]; sc = r["Step_Code"]
            ct = None; setup = 0; yld = 1.0; role = r.get("Role",""); mach = r.get("Machine","")
            if lib is not None and (pid, sc) in lib.index:
                lr = lib.loc[(pid,sc)]
                ct = float(lr["CT_s"]) if not pd.isna(lr["CT_s"]) else None
                setup = float(lr["Setup_s"]) if not pd.isna(lr["Setup_s"]) else 0.0
                yld = float(lr["Yield"]) if not pd.isna(lr["Yield"]) else 1.0
                if not r.get("Role"): role = lr.get("Role","")
                if not r.get("Machine"): mach = lr.get("Machine","")
            if not pd.isna(r.get("CT_s_override", None)): ct = float(r["CT_s_override"])
            if not pd.isna(r.get("Setup_s", None)): setup = float(r["Setup_s"])
            if not pd.isna(r.get("Yield_override", None)): yld = float(r["Yield_override"])

            if not self.model.ts.empty and use_ts != "None":
                sub = self.model.ts[(self.model.ts["Process_ID"]==pid) & ((self.model.ts["Element_ID"]==sc) | (self.model.ts["Step_Name"]==r["Step_Name"]))]
                if not sub.empty:
                    if use_ts=="Median":
                        ct = float(sub["Duration_s"].median())
                    else:
                        ct = float(sub["Duration_s"].quantile(0.95))

            qty_factor = float(r.get("Qty_Factor",1) or 1)
            eff_ct = (ct or 0.0) / max(oee, 1e-6)
            seconds = setup + eff_ct * qty * qty_factor
            hours = seconds / 3600.0
            total_hours += hours

            results.append({
                "Seq": r["Seq"],
                "Step_Name": r["Step_Name"],
                "Role": role,
                "Machine": mach,
                "Setup_s": round(setup,2),
                "CT_s": round(ct or 0.0,2),
                "Yield": yld,
                "Qty_Factor": qty_factor,
                "Hours": round(hours,3)
            })

        for i in self.gv_est.get_children(): self.gv_est.delete(i)
        for row in results:
            self.gv_est.insert("", "end", values=[row[k] for k in ["Seq","Step_Name","Role","Machine","Setup_s","CT_s","Yield","Qty_Factor","Hours"]])

        labor_cost = 0.0; machine_cost = 0.0
        for row in results:
            if row["Role"] in role_rate:
                labor_cost += row["Hours"] * role_rate[row["Role"]]
            if row["Machine"] in mach_rate:
                machine_cost += row["Hours"] * mach_rate[row["Machine"]]
        overhead_cost = overhead * total_hours
        total_cost = labor_cost + machine_cost + overhead_cost
        unit_cost = total_cost / max(qty,1)
        lead_days = total_hours / 24.0

        self.lbl_tot.config(text=f"Total Hours: {total_hours:.2f} | Labor ${labor_cost:,.0f} + Machine ${machine_cost:,.0f} + OH ${overhead_cost:,.0f} = Total ${total_cost:,.0f} | Unit ${unit_cost:,.2f} | Lead ~{lead_days:.1f} days")

        eid = "EST-" + uuid.uuid4().hex[:8].upper()
        new_est = pd.DataFrame([{
            "Est_ID": eid, "Date": dt.datetime.now(), "Customer":"", "Product":"", "Qty": qty, "Flow_ID": fid,
            "Total_Hours": total_hours, "Labor_Cost": labor_cost, "Machine_Cost": machine_cost,
            "Overhead_Cost": overhead_cost, "Total_Cost": total_cost, "Unit_Cost": unit_cost,
            "Lead_Time_days": lead_days, "Assumptions": f"TS={self.cb_ts.get()} OEE={oee}", "Generated_By": os.getlogin() if hasattr(os,'getlogin') else ""
        }])
        self.model.est = pd.concat([self.model.est, new_est], ignore_index=True)
        self._save()

    def _plot_time(self):
        rows = [self.gv_est.item(i)["values"] for i in self.gv_est.get_children()]
        if not rows: 
            messagebox.showinfo("No data","Run an estimate first."); return
        names = [r[1] for r in rows]; hrs = [float(r[-1]) for r in rows]
        plt.figure(); plt.bar(names, hrs)
        plt.title("Hours by Step")
        plt.ylabel("Hours")
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout(); plt.show()

    def _export_routing(self):
        fid = self.cb_flow.get().strip()
        if not fid:
            messagebox.showinfo("Select flow","Pick a Flow ID."); return
        rows = [self.gv_est.item(i)["values"] for i in self.gv_est.get_children()]
        if not rows:
            messagebox.showinfo("No data","Run an estimate first."); return
        export_id = "RTE-" + uuid.uuid4().hex[:6].upper()
        out = []
        for r in rows:
            seq, step, role, mach, setup, ct, yld, qf, hrs = r
            run_per_unit = float(ct)
            wc = mach or role
            out.append({"Export_ID": export_id, "Flow_ID": fid, "Seq": seq, "Operation": step, "WorkCenter": wc, "Setup_s": setup, "Run_s_per_unit": run_per_unit, "Yield": yld, "Notes": ""})
        self.model.rex = pd.concat([self.model.rex, pd.DataFrame(out)], ignore_index=True)
        self._save()
        messagebox.showinfo("Routing", f"Exported routing rows under Export_ID={export_id}")

    # ---------- Capabilities ----------
    def _build_cap(self):
        top = ttk.Frame(self.tab_cap); top.pack(fill=tk.X, padx=8, pady=6)
        ttk.Button(top, text="Add Capability", command=self._cap_add).pack(side=tk.LEFT)
        ttk.Button(top, text="Delete Selected", command=self._cap_del).pack(side=tk.LEFT, padx=6)
        ttk.Button(top, text="Save", command=self._save).pack(side=tk.RIGHT)
        cols = ["Process_ID","Capability","Limit_Value","Units","Notes"]
        self.gv_cap = ttk.Treeview(self.tab_cap, columns=cols, show="headings")
        for c in cols: self.gv_cap.heading(c, text=c); self.gv_cap.column(c, width=160, anchor="w")
        self.gv_cap.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)
        self._refresh_cap()

    def _refresh_cap(self):
        for i in self.gv_cap.get_children(): self.gv_cap.delete(i)
        for _, r in self.model.cap.iterrows():
            self.gv_cap.insert("", "end", values=[r.get(c,"") for c in self.gv_cap["columns"]])

    def _cap_add(self):
        self.model.cap = pd.concat([self.model.cap, pd.DataFrame([{"Process_ID":"","Capability":"","Limit_Value":"", "Units":"","Notes":""}])], ignore_index=True)
        self._refresh_cap()

    def _cap_del(self):
        sel = self.gv_cap.selection()
        if not sel: return
        vals = [self.gv_cap.item(s)["values"] for s in sel]
        df = self.model.cap
        mask = ~df.apply(lambda r: [r.get("Process_ID",""), r.get("Capability","")] in [[v[0], v[1]] for v in vals], axis=1)
        self.model.cap = df[mask].reset_index(drop=True)
        self._refresh_cap()

    def _open_wb(self):
        p = filedialog.askopenfilename(title="Open Master SIPOC workbook", filetypes=[("Excel","*.xlsx")])
        if not p: return
        self.model = Model(p)
        # refresh all tabs
        self._refresh_tree(); self._refresh_raci(); self._refresh_lib(); self._refresh_ft(); self._refresh_fs(None); self._refresh_cap(); self._refresh_rates()

    def _save(self):
        # ensure derived fields are consistent before save: recompute all Levels from parent relationships
        df = self.model.registry.copy()
        # build a map of parent levels
        levels = {}
        # determine level via BFS from roots
        all_pids = set(df["Process_ID"].astype(str))
        # roots
        roots_idx = df.index[df["Parent_ID"].astype(str).isin(["","nan"]) | ~df["Parent_ID"].astype(str).isin(all_pids)]
        queue = [(i, 0) for i in roots_idx]
        visited = set()
        children = {}
        for i, r in df.iterrows():
            children.setdefault(str(r["Parent_ID"]).strip(), []).append((i, r["Process_ID"]))
        while queue:
            idx, lvl = queue.pop(0)
            if idx in visited: continue
            visited.add(idx)
            levels[idx] = lvl
            pid = str(df.loc[idx, "Process_ID"]).strip()
            for ci, _ in children.get(pid, []):
                queue.append((ci, lvl+1))
        # write back
        for i, lvl in levels.items():
            df.loc[i, "Level"] = int(lvl)
        self.model.registry = df
        # save all sheets
        self.model.save()
        # refresh
        self._refresh_tree(); self._refresh_raci(); self._refresh_lib(); self._refresh_ft(); self._refresh_fs(None); self._refresh_cap(); self._refresh_rates()
        messagebox.showinfo("Saved", f"Workbook saved:\n{self.model.path}")

if __name__ == "__main__":
    App().mainloop()
