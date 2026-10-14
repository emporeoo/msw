# Passive development gate probe

Phase 5A diagnostic tool using only the Python standard library. It reads the
project's extracted native descriptor catalog as JSON. It never imports or runs
recovered game code.

From `D:\projects\superwar`:

```powershell
.\.venv\Scripts\python.exe server\dev_gate_probe\probe.py --bind 192.168.1.42 --port 22104 --out analysis\live-transport\runs\client-NEW-RUN --duration 180
```

Verify the current host address before reusing it. The output directory must be
new and below `analysis/live-transport`. Wildcard and public binds are rejected.
No firewall or router settings are changed by the tool.

UDP records every datagram, including unexpected ones. It recognizes exactly
`01` followed by 21 zero bytes and sends nothing. TCP accepts multiple connections,
handles partial stream reads, and stops globally at the first complete outer RPC
frame. It sends no application bytes. The OS still performs ordinary TCP ACK/FIN
processing. Unknown method indices and protobuf errors remain visible in the
saved evidence. Invalid/oversized framing stops the run without reinterpretation.

`first_rpc.json` uses native service-local method indices from
`analysis/protocol-login/message_catalog.json`. Only Void and
ConnectServerRequest are decoded, using the descriptor's byte and enum fields.
Byte values remain hex. No MessagePack, crypto, account, entity or login response
implementation is included. A valid frame from another program is not proof of
client compatibility; corroborate the selected client gate and traffic origin.

Each run writes `events.jsonl`, `run.json`, `udp_capture.json`, `tcp_capture.json`
and `first_rpc.json`. Events contain UTC timestamps and monotonic times. Fallback
timing is calculated only when an expected UDP probe and the captured RPC's TCP
connection share a source IP. It is evidence correlation, not an assumed client
timeout constant. In MuMu NAT, the source observed on the PC is the PC LAN IP.

For validation:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s server\dev_gate_probe -p test_probe.py -v
```

The tests send synthetic traffic only to loopback. All their captures are marked
`synthetic-test` and stored in the ignored `analysis/live-transport/validation`
directory. The observed MSW SDK blocker and full procedure are in
`analysis/live-transport/REPORT.md` and `test_runbook.md`.
