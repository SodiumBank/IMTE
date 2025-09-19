
import os, csv

LOCAL_ROOT = r"C:\IMTE_LOG"
USERCERTS_CSV  = os.path.join(LOCAL_ROOT, "user_certs.csv")

def main():
    if not os.path.exists(USERCERTS_CSV):
        print("No user_certs.csv found."); return
    with open(USERCERTS_CSV, "r", encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    if not rows: print("Empty user_certs.csv"); return
    hdr = rows[0]; idx = {h:i for i,h in enumerate(hdr)}
    changed = False
    if "inspector" not in idx:
        hdr.append("inspector"); idx["inspector"] = len(hdr)-1
        for r in rows[1:]:
            r.append("NO")
        changed = True
    tmp = USERCERTS_CSV + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows[1:])
    os.replace(tmp, USERCERTS_CSV)
    print("Migration complete." if changed else "No changes needed.")

if __name__ == "__main__":
    main()
