# Phase 5A controlled transport attempt

2026-10-14, Asia/Kuala_Lumpur. **Incomplete. No real MSW UDP probe or application
RPC was captured.** The failing layer is the SDK session check before manual
server selection and ConnectGate. The built-in guest path returns a service
shutdown notice. This is not evidence of a KCP, TCP, framing or firewall failure.

## What was proven

The installed client requested the expected formal discovery URL and accepted
the document append hook. Runtime logs show `valid_server=[18, 950104]`, with the
original server 18 still auto-selected. Thus the development row was loaded and
considered valid, but development-gate selection and client-to-probe transport
redirection were **not** proven. No Enter Game attempt was made against server 18.

The actual document directory was confirmed by the engine's document engine.xml
lookup, launcher document package paths, generated files and ADB access:

```
/storage/emulated/0/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/Documents
```

`/sdcard` resolves to the same storage. No recovered code was run to call
get_doc_dir. The runtime path evidence is in `document_path_evidence.txt`; the
discovery and valid-server evidence is in `startup_evidence.txt`.

The exact staged document `server_list` row was:

```
950104 Phase5A_DEV pub dev5a 192.168.1.42:22104
```

The distinct number did not collide with the accepted runtime list. Its cluster
had exactly one gate, preventing random selection within that entry from choosing
an original gate. `pub` was chosen because the inspected original selection code
admits it for a non-audit build; parsing `gbform` does not itself establish normal
selectability. The installed build confirmed the `pub` row in its valid list.

The existing empty document file `7758521` was also staged to enable manual server
selection, based on login_main.IsHasKey. Both files were initially absent. Clicking
the region/server selector still invoked SDK login before the server list appeared.
The switch was tested but did not establish successful manual-selection behavior.

No script/config overlay, DNS change, proxy, native patch or APK rebuild was used.
The preferred document hook was accessible and loaded, so cleaner redirection
methods were not disproven. DNS would not resolve the observed SDK-session barrier.

## Device and preservation

Initially ADB had no target. The installed MuMu CLI identified stopped instance 0,
`Android Device`. It was started for this test and reported ADB `127.0.0.1:16384`.
Android 15 reports model SM_A528B and ABI support x86_64/arm64-v8a/x86.

This instance had no MSW installation. The preserved original APK was installed
without replacement flags, and the exact preserved OBB bytes were copied from the
workspace's `.zip` filename to the manifest's standard `.obb` path. Package:
`com.netease.g104na.gb`, versionCode 164, versionName 3.23.0. Local and installed APK
hashes match; local and device OBB hashes match. `environment.json` records hashes.

The original startup script version was 3.23.1293. Canceling the normal resource
update exited MSW, so its built-in updater was allowed to complete. The loaded
script/resource version then displayed **3.23.1327**, engine **3.23.0 (2.29.1)**.
The installed ARM64 libclient.so matches the original APK's ARM64 library. Phase 4
analyzed ARMv7 and older original scripts, so build/ABI differences remain explicit.
No revival overlay or recovered .py/.pyc files were installed or executed.

run-as failed because the package is not debuggable. External document access
worked without root. A fresh document-directory backup is retained in ignored
`private/documents-before-test`. It contained an empty NTDetectCache; MSW had no
pre-existing account data in this instance. Personal Google account selection was
canceled. The existing SDK guest option was used, without any project auth service
or synthetic account state. Unrelated media access was denied.

## Host and reachability

The active PC adapter was Ethernet, `192.168.1.42/24`, gateway `192.168.1.2`.
Wi-Fi's configured `192.168.1.4` was disconnected and was not selected.
The chosen numeric UDP/TCP port was **22104**. Both listeners were independently
confirmed by Windows, owned by the same probe process. Windows Firewall remained
enabled; no rules or router settings were changed.

MuMu uses `10.0.2.15/24` on wlan0 and routes the PC LAN address through `10.0.2.2`.
Two pings succeeded with 0% loss. A separate, explicitly synthetic netcat check
proved UDP and TCP delivery to 192.168.1.42:22104. MuMu NAT made the PC-observed
source address 192.168.1.42. No listener was bound to a wildcard or public address,
and no port forwarding was configured.

## Real-client observation

The passive real-client listener was bound at **01:52:19.181710 UTC** and stopped
at **01:55:19.185385 UTC**, after its configured 180-second observation window.
It captured zero datagrams and accepted zero TCP connections. The first SDK guest
attempt occurred during this window; the shutdown notice was subsequently
reproduced and recorded clearly in `private/guest-service-result.png`.

The notice states: "service for this game has stopped". SDK login was also invoked
by the attempted server-selector interaction. The development entry remained
unselected. No successful ConnectGate invocation was observed. No auth bypass,
login implementation, authentication response, account/player entity, lobby or
matchmaking work was attempted.

| Requested measurement | Result |
| --- | --- |
| First real UDP length/hex | Not captured; no bytes exist to report |
| Expected 22-byte probe | Not observed |
| UDP to TCP fallback timing | Unavailable, not zero |
| TCP fallback | Not observed; transport was not reached |
| First RPC frame/body/protobuf length | Unavailable |
| Method index/name | Unavailable; neither branch proven |
| Encryption/compression state | Still unknown |
| Login/handshake replies sent | Zero |

The root udp_capture.json, tcp_capture.json and first_rpc.json reproduce the actual
empty run results. The ignored `runs/client-20261014-01` directory contains original
events and run metadata. Synthetic frames are never substituted for client evidence.

## Harness validation and cleanup

Eight checks passed outside the socket-restricted execution sandbox: fragmented
headers/bodies, descriptor field decoding, trailing bytes, malformed protobuf,
missing required fields, unknown methods, invalid frame sizes, and actual UDP/TCP
loopback capture with no replies. Both candidate initial methods were exercised
synthetically. An earlier sandbox attempt blocked outbound loopback sockets; its
partial event files are not successful validation or live-client evidence.

The synthetic MuMu reachability run received a 29-byte marker datagram and the
manually supplied six-byte seed-shaped TCP fixture `020000000000`. Its entire run
is labeled synthetic-test. It proves reachability, not the active encryption branch
or fallback timing. See `validation.json` for exact paths and results.

MSW was force-stopped. The staged server_list and empty 7758521 files were hash
checked and removed, along with temporary files on /sdcard. Normal discovery data
was never overwritten. The new MSW installation and its official resource updates
remain available for a follow-up. Sensitive account-chooser screenshots were
removed. Remaining diagnostic screenshots and backups are ignored local artifacts.
MuMu was gracefully shut down and its stopped state confirmed, matching its initial
state. No UDP or TCP listener remained on port 22104. Original workspace APK/OBB
hashes were checked again and remained unchanged.

## Next action

Resume Phase 5A on an installation with a usable legitimate SDK session. Reapply
the isolated document hooks, prove selection of 950104, then run the existing
passive probe and stop at the first complete application RPC. If no such session
exists, investigate a separately scoped, newly authored transport-only diagnostic
entry point through a proven existing loader, without implementing authentication
or executing recovered modules. This is not implemented or proven here.

Phase 5B remains gated on that capture. No wire mismatch was observed because the
real client did not reach the development transport. See
`phase4_runtime_comparison.md`, `phase5b_requirements.md` and `test_runbook.md`.
