
"""
IPC‑HERMES‑9852 bridge/logger (minimal) — sits between two machines, forwards XML, logs events, and
optionally appends to your Master_SIPOC workbook (OEE_Logs, Time_Studies).

How it works
------------
- Listens for the "upstream" machine on PORT_UP (server).
- Connects out to the "downstream" machine at HOST_DOWN:PORT_DOWN (client).
- Forwards bytes both ways; parses XML messages opportunistically (BoardAvailable, MachineReady,
  StartTransport, StopTransport, BoardArrived/Departed if present), and writes a CSV "hermes_events.csv".
- Optional: writes cycle timestamps to Excel v0.5 (OEE_Logs).

This is a pragmatic starter; for production, validate against the official spec and your vendors’ implementations.
"""

import asyncio, argparse, datetime as dt, csv, os, json, traceback
import xml.etree.ElementTree as ET

DEFAULT_CFG = {
  "upstream_listen_port": 50100,
  "downstream_host": "127.0.0.1",
  "downstream_port": 50200,
  "log_csv": "hermes_events.csv",
  "workbook_path": "Master_SIPOC_v0.5.xlsx",
  "process_id": "P050",
  "machine_name": "LineBridge",
  "append_to_workbook": True
}

# Simple XML sniffing (accumulates until a closing tag)
def extract_messages(buf):
    msgs, rem = [], buf
    # naive split by '><' boundaries — Hermes is line- or chunk-based; we search for closing '>' and parse
    while True:
        if b"</" not in rem:
            break
        # try to find a full element by locating last '>'
        try:
            text = rem.decode('utf-8', errors='ignore')
            # Hermes messages are typically one top-level tag; split by '><' is unreliable; use heuristic by looking for XML declaration or start tags
            # We'll scan for known message names
            start_idx = None
            end_idx = None
            for tag in ["BoardAvailable","MachineReady","StartTransport","StopTransport","TransportFinished","BoardArrived","BoardDeparted","ServiceDescription","CheckAlive","Notification"]:
                s = text.find(f"<{tag}")
                e = text.find(f"</{tag}>")
                if s != -1 and e != -1 and (end_idx is None or e+len(tag)+3 < end_idx):
                    start_idx, end_idx = s, e+len(tag)+3
            if start_idx is None:
                break
            chunk = text[start_idx:end_idx]
            msgs.append(chunk)
            rem = text[end_idx:].encode("utf-8", errors="ignore")
        except Exception:
            break
    return msgs, rem

def parse_message(xml_text):
    try:
        el = ET.fromstring(xml_text)
        name = el.tag
        at = el.attrib
        return {"name": name, "attr": at}
    except Exception:
        return None

async def bridge(cfg):
    log_path = cfg["log_csv"]
    os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
    # CSV header
    if not os.path.exists(log_path):
        with open(log_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["ts","direction","name","attrs"])

    # Excel appender (lazy import)
    def append_oee(event_name):
        if not cfg.get("append_to_workbook"):
            return
        try:
            import openpyxl
            from openpyxl import load_workbook
            wb = load_workbook(cfg["workbook_path"])
            ws = wb["OEE_Logs"] if "OEE_Logs" in wb.sheetnames else wb.create_sheet("OEE_Logs")
            # Keep header if new
            if ws.max_row == 1 and ws["A1"].value is None:
                ws.append(["Date","Process_ID","Machine","Planned_Time_min","Run_Time_min","Downtime_min","Good_Count","Total_Count","Availability","Performance","Quality","OEE","Notes"])
            ws.append([dt.datetime.now().strftime("%Y-%m-%d %H:%M"), cfg["process_id"], cfg["machine_name"], "", "", "", "", "", "", "", "", "", event_name])
            wb.save(cfg["workbook_path"])
        except Exception as e:
            print("Workbook append failed:", e)

    # downstream connection
    async def handle_upstream(reader_u, writer_u):
        print("Upstream connected from", writer_u.get_extra_info("peername"))
        # connect to downstream
        reader_d, writer_d = await asyncio.open_connection(cfg["downstream_host"], cfg["downstream_port"])
        print("Connected to downstream", cfg["downstream_host"], cfg["downstream_port"])

        buf_u = b""
        buf_d = b""

        async def pump(src_reader, dst_writer, direction):
            nonlocal buf_u, buf_d
            buf = b""
            try:
                while True:
                    data = await src_reader.read(4096)
                    if not data:
                        break
                    dst_writer.write(data)
                    await dst_writer.drain()
                    # sniff XML
                    if direction == "U2D":
                        buf_u += data
                        msgs, rem = extract_messages(buf_u)
                        buf_u = rem
                    else:
                        buf_d += data
                        msgs, rem = extract_messages(buf_d)
                        buf_d = rem
                    for m in msgs:
                        parsed = parse_message(m)
                        if parsed:
                            with open(log_path, "a", newline="") as f:
                                csv.writer(f).writerow([dt.datetime.now().isoformat(timespec="seconds"), direction, parsed["name"], json.dumps(parsed["attr"])])
                            # lightweight hooks
                            if parsed["name"] in ("StartTransport","StopTransport","BoardArrived","BoardDeparted"):
                                append_oee(parsed["name"])
            except Exception as e:
                print("Pump error:", direction, e)
            finally:
                try:
                    dst_writer.close()
                    await dst_writer.wait_closed()
                except Exception:
                    pass

        t1 = asyncio.create_task(pump(reader_u, writer_d, "U2D"))
        t2 = asyncio.create_task(pump(reader_d, writer_u, "D2U"))
        await asyncio.wait([t1, t2], return_when=asyncio.FIRST_COMPLETED)
        writer_u.close(); await writer_u.wait_closed()

    server = await asyncio.start_server(handle_upstream, "0.0.0.0", cfg["upstream_listen_port"])
    adds = ", ".join(str(sock.getsockname()) for sock in server.sockets)
    print(f"HERMES bridge listening on {adds}; forwarding to {cfg['downstream_host']}:{cfg['downstream_port']}")
    async with server:
        await server.serve_forever()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="hermes_config.json")
    args = ap.parse_args()
    cfg = DEFAULT_CFG.copy()
    if os.path.exists(args.config):
        with open(args.config,"r") as f:
            cfg.update(json.load(f))
    try:
        asyncio.run(bridge(cfg))
    except KeyboardInterrupt:
        print("Stopped.")

if __name__ == "__main__":
    main()
