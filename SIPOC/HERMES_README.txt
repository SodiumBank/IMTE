IPC‑HERMES‑9852 bridge/logger — quick start
==========================================

What this does
- Accepts an upstream machine connection on a TCP port, connects out to the next (downstream) machine,
  forwards XML both ways, and logs Hermes messages to CSV.
- Optionally appends event timestamps to the v0.5 workbook’s OEE_Logs for visibility.

Why it works
- Hermes (IPC‑HERMES‑9852) is an open M2M protocol using TCP/IP and XML to replace SMEMA.
- Typical messages you will see: ServiceDescription, BoardAvailable, MachineReady, StartTransport,
  StopTransport, TransportFinished, and optionally BoardArrived/BoardDeparted.

Run
1) Edit hermes_config.json with your line’s IPs/ports.
2) Install deps:  pip install openpyxl
3) Start:        python hermes_bridge.py --config hermes_config.json

Routing the traffic
- Configure the upstream machine to connect to this bridge (host:port = upstream_listen_port).
- Configure the bridge to connect to the real downstream (downstream_host:port).

Outputs
- hermes_events.csv: ts, direction(U2D/D2U), message name, attributes(JSON)
- Master_SIPOC_v0.5.xlsx: OEE_Logs tab receives lightweight event entries when enabled.

Notes
- This is a minimal bridge. For production, implement full schema validation, timeouts, and heartbeats.
- If you need a passive tap, use a SPAN/mirror port and a packet capture; Hermes is plain TCP/XML.

