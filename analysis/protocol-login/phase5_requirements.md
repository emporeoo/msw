# Phase 5 first live test readiness

## Decision

Ready to plan and start a controlled endpoint/transport observation once the installed client and LAN target are available. **Not ready to claim a complete compatible gate/login integration.** The full Phase 4 exit criteria remain open for active session config, demonstrated redirection, KCP data demultiplexing and session API compatibility. No live test was performed in Phase 4.

## Exact first experiment

1. Record the installed Android package/build, native library hash, overlay version and actual game document directory. Use a snapshot/backed-up test installation. Ensure normal startup reaches login UI with selected account/region and accepted resource versions.
2. Choose the actual PC LAN IP and a dedicated gate port. Establish the single dev gate using the document server_list route if valid discovery is available. Otherwise first prove local resource/overlay discovery, or use the isolated DNS/TLS discovery route in redirect_plan.md. Keep original gate tuples out of the selected random pool. Record login_gate_info.
3. In the later Phase 5 task, prepare a minimal **UDP capture/listener** on that address/port and retain timestamps, source/destination, raw lengths and hex, plus packet capture. In this phase no listener/backend is implemented. Tap ordinary online entry once.
4. First acceptance: PC receives the native 22-byte payload `01` plus 21 zero bytes. This proves redirection and identifies the native KCP handshake. It does **not** prove that the transport or account login is established. Preserve failure/retry/TCP attempts as evidence.
5. Second acceptance, after implementing/validating the observed custom handshake in Phase 5: complete 02/03/04 transport exchange and log the first **gate RPC**, `seed_request` or `connect_server` according to the actual client config. Resolve native KCP framing/extensions before interpreting payload as gate bytes. Decode with the extracted native descriptors.
6. Recommended first **application-RPC** experiment on the original client: log UDP on the selected dev port without completing its KCP handshake, and accept TCP on the same port. The initial KCP timeout leads `_ConnectFailed -> _CheckTCPConnection -> USE_KCP=False -> TryConnectServer`; preserved bytecode confirms it skips final cleanup. The TCP accept should expose the first clear gate frame: seed_request (index 0, body length 2) if encryption is configured, otherwise connect_server (index 2). No crypto reply is needed to capture that first request. This is the supported original fallback path, with live timing/event success still to verify. A separate dev config/overlay can later disable encryption/compression for a connect_server/account test if necessary, after proving its loader precedence.
7. Optional bounded response, only after transport/session framing is validated: send connect_reply CONNECTED, indexed AccountAvatar create with valid ObjectId and MessagePack empty map, then indexed become_player. Capture the outgoing TryLoginGame request and stop. Schema-valid clear examples are supplied; their transformed packet bytes and runtime sufficiency are not yet validated.

Use sanitized decoded logs after preserving access-controlled raw evidence; SDK tokens/device/account info can occur in TryLoginGame. Do not fabricate them for a claim of original-client compatibility. Keep the observation milestone distinct from authentication acceptance and lobby success.

## Prerequisites before an account response test

* Resolve resource override precedence or successful DNS/TLS discovery on the actual installation, plus selected server/region behavior.
* Expand/read the packaged 264-byte configs with a compatible Oodle decoder, or obtain their runtime values on the future client test. Record enforce_encryption, zipped_channel, loginkeypath and selected script header branch.
* If retaining KCP, resolve its native packet multiplexing and extensions, not just handshake opcodes.
* If encryption is active, reconcile integer seed callback versus Python seed.seed, and raw SessionKey wrapper versus native server RSA expectation; establish actual key exchange and cipher state.
* Verify registered salt/index values, entity IDs, engine globals and account region at runtime. Full PlayerAvatar/bootstrap remains a later bounded milestone.

A request-only capture via TCP fallback does not need PlayerAvatar profile reconstruction or Oodle config decoding: its first method ID reveals which branch is active. A working account response cannot be honestly called ready while the session prerequisites are unknown. The exact recommended first Phase 5 test is therefore: isolate the dev gate, log original UDP sync_1, let it timeout, accept original TCP fallback, log its first native gate frame, and stop before any invented login/profile reply.
