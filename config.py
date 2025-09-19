
import os

APP_TITLE = "IMTE Logger (AS9100)"
APP_VER   = "1.8.0-mod"

LOCAL_ROOT = r"C:\IMTE_LOG"
SHARE_ROOT = r"C:\Users\danie\Desktop\Shares1"  # network while testing

USERS_CSV      = os.path.join(LOCAL_ROOT, "users.csv")
USERS_SIG      = os.path.join(LOCAL_ROOT, "users.csv.sig")
USERCERTS_CSV  = os.path.join(LOCAL_ROOT, "user_certs.csv")
USERCERTS_SIG  = os.path.join(LOCAL_ROOT, "user_certs.csv.sig")

HEADER_ALIASES = {
    "MWO": ["work_order", "mwo", "wo", "WorkOrder"],
    "work_order": ["MWO", "wo", "WorkOrder"],
    "imte_asset": ["IMTE", "asset_tag", "asset", "imte"],
    "ts_local": ["local_ts", "timestamp_local"],
    "ts_utc": ["utc_ts"],
}

IMTE_HEADERS = [
    "entry_id","ts_utc","ts_local","user","work_order","imte_asset",
    "cal_status","cal_last","cal_due","cal_make","cal_model","cal_sn","cal_cert_path","comments"
]
IMTE_SHOW = ["entry_id","ts_local","work_order","imte_asset","cal_status","cal_last","cal_due","comments"]

BAKE_HEADERS = [
    "entry_id","ts_utc","ts_local","user","work_order","oven_asset",
    "start_date","start_time","end_date","end_time","temp_C","comments",
    "performed_by","performed_name",
    "approved_by","approved_name","approved_ts","approval_note",
    "deviation_ok","deviation_by","deviation_name","deviation_ts","deviation_note",
    "cal_status","cal_last","cal_due","cal_make","cal_model","cal_sn","cal_cert_path"
]
BAKE_SHOW = ["entry_id","ts_local","work_order","oven_asset","start_date","start_time","end_date","end_time","temp_C","comments","cal_status","cal_last","cal_due"]

CLEAN_HEADERS = ["entry_id","ts_utc","ts_local","user","work_order","test_type","lot","boards","result_ug_cm2","limit_ug_cm2","result",
                 "approved_by","approved_name","approved_ts","approval_note"]
CLEAN_FIELDS = [("MWO","work_order",18,"entry"),("Test Type","test_type",14,"combo",["ROSE","Ionics","FTIR","UV-Inspect"]),
                ("Lot","lot",12,"entry"),("Boards","boards",8,"entry"),("Result µg/cm²","result_ug_cm2",10,"entry"),
                ("Limit µg/cm²","limit_ug_cm2",10,"entry"),("Result","result",8,"combo",["PASS","FAIL"])]

POLY_HEADERS = ["entry_id","ts_utc","ts_local","user","work_order","material","mix_ratio","batch_id","pot_life_min","cure_profile","notes",
                "approved_by","approved_name","approved_ts","approval_note"]
POLY_FIELDS = [("MWO","work_order",18,"entry"),
               ("Material","material",16,"entry"),
               ("Mix Ratio","mix_ratio",10,"entry"),
               ("Batch ID","batch_id",12,"entry"),
               ("Pot Life (min)","pot_life_min",10,"entry"),
               ("Cure Profile","cure_profile",18,"entry"),
               ("Notes","notes",24,"entry")]

TENSILE_HEADERS = ["entry_id","ts_utc","ts_local","user","work_order","spec","gage_length_mm","crosshead_mm_min","peak_load_N","result","notes",
                   "approved_by","approved_name","approved_ts","approval_note"]
TENSILE_FIELDS = [("MWO","work_order",18,"entry"),
                  ("Spec","spec",16,"entry"),
                  ("Gage L. (mm)","gage_length_mm",10,"entry"),
                  ("Crosshead (mm/min)","crosshead_mm_min",16,"entry"),
                  ("Peak Load (N)","peak_load_N",12,"entry"),
                  ("Result","result",10,"combo",["PASS","FAIL"]),
                  ("Notes","notes",24,"entry")]

TAB_REQUIREMENTS = {
    "IMTE":    ["ESD"],
    "BAKEOUT": ["ESD"],
    "CLEAN":   ["ESD","NASA-STD-8739.1/6"],
    "POLY":    ["ESD","NASA-STD-8739.1/6"],
    "TENSILE": ["ESD","IPC/WHMA-A-620"],
}

INSPECTION_QUALIFYING_CERTS = {"NASA-STD-8739.6", "IPC-A-610", "IPC/WHMA-A-620", "J-STD-001"}

DATE_FMT = "%Y-%m-%d"
TIME_FMT = "%H:%M"
