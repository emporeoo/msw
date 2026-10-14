# Phase 5A passive runbook

Run from `D:\projects\superwar`. This test stops after the first complete gate RPC.
The probe sends no KCP handshake or application response.

## Prerequisite: usable SDK session

The fresh tested MSW installation cannot currently pass its SDK guest login:
it reports service shutdown. Server selection invokes SDK login first. Complete
or establish a legitimate usable session on the test installation before starting
the capture window. Do not fabricate authentication data. If the shutdown notice
returns, record that layer and stop this procedure. Discovery-only acceptance is
not transport redirection success.

The known target is MuMu instance 0, Android Device, Android 15, ADB
`127.0.0.1:16384`, package `com.netease.g104na.gb`. It was stopped before this task.
MSW was newly installed from the original APK and OBB; its own updater now displays
3.23.1327. Use a snapshot or back up relevant app documents before changes. Never
clear app data when relying on an existing SDK session.

```powershell
& 'D:\Program Files\Netease\MuMuPlayer\nx_main\mumu-cli.exe' info --vmindex 0
& 'D:\Program Files\Netease\MuMuPlayer\nx_main\mumu-cli.exe' control --vmindex 0 launch
& 'D:\Program Files\Netease\MuMuPlayer\nx_main\mumu-cli.exe' adb --vmindex 0 --cmd connect
adb devices -l
```

Read the current CLI-reported ADB endpoint. Do not assume its port is unchanged.

## 1. Verify host, route and reserved port

```powershell
Get-NetIPConfiguration
Get-NetIPInterface -AddressFamily IPv4
Get-NetConnectionProfile
$phase5Serial = '127.0.0.1:16384'
$phase5HostIp = '192.168.1.42'
$phase5Port = 22104
adb -s $phase5Serial shell ip -4 addr
adb -s $phase5Serial shell ip route get $phase5HostIp
adb -s $phase5Serial shell ping -c 2 -W 2 $phase5HostIp
Get-NetUDPEndpoint -LocalPort $phase5Port -ErrorAction SilentlyContinue
Get-NetTCPConnection -LocalPort $phase5Port -ErrorAction SilentlyContinue
```

192.168.1.42 was observed on active Ethernet. Revalidate before reuse. The tested
MuMu route delivers packets through host NAT, with source 192.168.1.42 observed by
the PC. The tested route needed no firewall change. Any future reachability check
that sends a synthetic frame must use a separate run marked synthetic-test, then
close that run before the real capture. Do not create public port forwarding.

## 2. Stage the document hooks

The confirmed document directory is:

```
/storage/emulated/0/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/Documents
```

```powershell
$phase5Doc = '/sdcard/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/Documents'
adb -s $phase5Serial shell ls -la $phase5Doc
```

Check whether server_list and 7758521 already exist. Back up each existing file
before modifying it. In the recorded fresh test both were absent. Preserve any
unrelated rows and restore them afterward. Use the project `server_list` file,
after changing its endpoint if the verified PC address or chosen port differs.

```
950104 Phase5A_DEV pub dev5a 192.168.1.42:22104
```

Check that 950104 is absent from remote/other development rows. The recorded valid
runtime list contained only 18 before the dev row. Never append to an original
server number: append semantics retain its original random gate pool.

```powershell
adb -s $phase5Serial push analysis\live-transport\server_list "$phase5Doc/server_list"
adb -s $phase5Serial shell touch "$phase5Doc/7758521"
adb -s $phase5Serial shell cat "$phase5Doc/server_list"
```

The server_list hook requires a valid remote list with footer `QWJq7w9y9&V%`.
The document row needs no footer. The empty 7758521 file is the existing manual
server-selection switch, not an SDK login bypass. The tested fresh installation
still could not open the selector because SDK login failed first.

## 3. Start and verify the passive listeners

```powershell
$phase5Run = 'analysis\live-transport\runs\client-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
.\.venv\Scripts\python.exe server\dev_gate_probe\probe.py --bind $phase5HostIp --port $phase5Port --out $phase5Run --duration 180 --traffic-origin live-client
```

Keep this terminal running. A listeners_bound event must show both UDP and TCP.
In another terminal inspect Get-NetUDPEndpoint and Get-NetTCPConnection on the
chosen address/port. A sandbox socket restriction is distinct from a device or
firewall problem; run the permitted local listener outside that restriction.

## 4. Select and initiate exactly the dev gate

Launch MSW. Confirm successful discovery and that 950104 appears as a valid entry.
Select **Phase5A_DEV / 950104** explicitly through the existing selector. Confirm
the selection stays active across discovery refresh and region updates. Runtime
login_server_info/ConnectGate logs must identify the single tuple
`192.168.1.42:22104`. Preserve only necessary logs with account/token data removed.
Never press Enter Game while an original server is selected.

With selection verified and the original SDK/region/agreement prerequisites
satisfied, press Enter Game once. Leave KCP enabled. Do not change encryption or
compression flags for the primary observation.

## 5. Observe and stop

The first expected datagram is 22 bytes, `01` plus 21 zeros. Preserve every mismatch
as received. The harness records source, destination, UTC time, monotonic time,
length and hex, and sends nothing. Allow the client's own retry/timeout sequence
to run. Do not synthesize a 02 reply or force TCP manually.

TCP should subsequently connect to the same port. The harness records accepts and
raw chunks, buffers fragmented input, and parses only
`LE32(body length) | LE16(method index) | protobuf bytes`. It closes all listeners
after the first complete frame, including an unexpected method. An invalid length
stops with framing_mismatch and preserves raw bytes. No reply is sent.

Measure first expected probe to TCP accept, last expected probe to TCP accept,
and first probe to complete RPC from run.json. A single 5-second start_game argument
does not establish total fallback time. If no probe exists, timing is unavailable.

For method 0, the descriptor says seed_request/Void. For method 2, it says
connect_server/ConnectServerRequest. Record frame/body/protobuf lengths, full hex,
descriptor hash, safe decoded fields and any schema errors. Do not infer encryption
state from synthetic packets or from a connection without a complete frame.

## 6. Record and roll back

Stop MSW after observation. Restore prior document files, or remove only files
created for this test after checking their hashes/content. The recorded staged
server_list SHA256 is in endpoint_used.json; the recorded 7758521 was empty.
Keep original APK/OBB and remote discovery untouched. Remove any specifically
added firewall rule, proxy or DNS change; none was added in the recorded run.

Keep raw run files under ignored runs, screenshots/backups under ignored private,
and synthetic checks under ignored validation. Publish sanitized analysis only.
Update REPORT.md, environment.json, endpoint_used.json, the capture summaries and
Phase 4 comparison. Mark Phase 5A complete only when the real probe, natural TCP
fallback and complete identified first RPC are proven.
