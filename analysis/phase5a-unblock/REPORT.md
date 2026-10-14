# Phase 5A unblock and real first-RPC capture

**Complete.** The installed ARM64 client reached its normal ConnectGate path,
sent the expected 22-byte UDP handshake probe, timed out naturally, fell back to
TCP, and sent `connect_server` at method index **2**. The passive probe closed
after that first complete frame. No KCP, seed, connect, entity, or login response
was sent. No AccountAvatar/PlayerAvatar was created by project tooling.

Run: 2026-10-14, host UTC 03:13:55.020537 through 03:18:46.460411. Package
`com.netease.g104na.gb`, engine 3.23.0, scripts 3.23.1327, ARM64 library SHA256
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.

## Proven override

The loose runtime config is
`/storage/emulated/0/Android/data/com.netease.g104na.gb/files/Netease/g104naxx2gb/neox.xml`.
It is outside APK/OBB and was backed up before changing it. A `discrete`, `sys`
loader was prepended to its `script` filesystem, rooted at
`%DOC_DIR%/dev-phase5a/script`. The existing importer then loaded
`Documents/dev-phase5a/script/game_hall/__init__.nxs` instead of the empty base
package initializer. Existing official updater and OBB loaders were retained.

The harmless `PHASE5A_OVERRIDE_MARKER_20261014_A` printed at device time
11:11:22.792, with `sys.path=['script']`. Only newly authored project source was
compiled, by the client. The host assembled a small marshal wrapper using the
existing opcode map and inverted the existing decoder's NXS transformation;
the output was independently decoded back to its original marshal bytes.
No recovered game module was imported/executed on the host or recompiled/staged.

The first experiment using `Documents/engine.xml` was opened by the engine but
did **not** load the marker. It was removed. The proven workflow uses the loose
runtime `neox.xml`, not that document attribute overlay. See
[loader evidence](override_loader.md), [marker record](override_marker_test.json),
and [repeatable workflow](../../dev-overrides/README.md).

## Exact SDK and selection changes

The SDK delivered `LoginCallback-onFailure`, code 1002, minor_status 102, with the
shutdown sentence. After dismissing the SDK notice, Python received error 10.
The ordinary branch does not run `BuildChannelInfo`, `LoginChannelSuccCb`, or
`TryEnterGame`. `IsLogin()` additionally requires native `is_login` and a nonempty
UID, so selector and Enter Game restart SDK login. The shutdown sentence is now
confirmed as the SDK callback's message; its upstream remote/local/cache source
is still unproven. It is separate from Python generic prompt 4607.

The development hook intercepts **only** error 10/code `'1002'`, channel
`netease_global`, in the LOGIN stage, with a valid 950104 row and empty UID, UIN,
SESSION. It sets a process-local diagnostic flag, calls the existing
`LoginChannelSuccCb` and `TryEnterGame`, and lets the Python `IsLogin()` guard
pass only under that flag during LOGIN. Native SDK login remains false; identity
and token stay empty. It does not call `BuildChannelInfo`, fake an SDK account,
or report game-server success.

The normal document server list admits
`950104 Phase5A_DEV pub dev5a 192.168.1.42:22104`. A wrapper around
`Panel.SetLoginEntryInfoByRegion` uses the real `SetLoginEntryInfo` setter for
this validated row. The DoEnterGame wrapper reasserts that selection and refuses
entry without the observed SDK condition. A ConnectGate guard logs and validates
the selected row and endpoint, then invokes the original function unchanged.
The original selection remains in the valid list; no unrelated service was
redirected. Runtime repeated refreshes report `auto_select=950104`, and the UI
shows Phase5A_DEV. See [SDK detail](sdk_unblock.md) and
[selection detail](server_selection_override.md).

## Live wire evidence

| Measurement | Observed value |
| --- | --- |
| First ConnectGate guard, device clock | 11:18:38.302 +08:00 |
| Original KCP start, device clock | 11:18:38.390 +08:00 |
| First UDP receive, host clock | 03:18:41.273849 UTC |
| UDP source -> destination, host NAT view | 192.168.1.42:55678 -> 192.168.1.42:22104 |
| Initial UDP bytes | `01000000000000000000000000000000000000000000` |
| Initial UDP length | 22 bytes |
| Additional UDP datagrams | Nine one-byte `01` retries, about 500 ms apart |
| KCP timeout, device clock | 11:18:43.397; 5007 ms after original KCP start |
| Change to TCP, device clock | 11:18:43.529; 132 ms after timeout |
| TCP accept, host clock | 03:18:46.418947 UTC |
| TCP source -> destination, host NAT view | 192.168.1.42:58162 -> 192.168.1.42:22104 |
| First 22-byte probe -> TCP accept | 5145.0978 ms, host monotonic clock |
| Last UDP datagram -> TCP accept | 633.2282 ms |
| First TCP chunk | 40 bytes, one complete frame |
| First complete RPC record, host clock | 03:18:46.457011 UTC |
| Frame / body / protobuf sizes | 40 / 36 / 34 bytes |
| Method | `connect_server`, index 2 |
| Replies sent | 0 UDP datagrams, 0 TCP application bytes |

First TCP bytes and complete frame:

```text
24000000020010001a1836616365663439333432316161396231633731626361653022002a003200
```

Protobuf payload:

```text
10001a1836616365663439333432316161396231633731626361653022002a003200
```

Known `ConnectServerRequest` descriptor fields decode as:

| Field | Value |
| --- | --- |
| 2: type | 0, NEW_CONNECTION |
| 3: deviceid | `6acef493421aa9b1c71bcae0` |
| 4: entityid | empty bytes |
| 5: authmsg | empty bytes |
| 6: dstn | empty bytes |

All known required fields are present; no trailing bytes exist. This deviceid
was generated by the installed transport, not authored as an SDK identity.
Runtime logs explicitly say `session encryption is disabled`. No seed_request
preceded this frame. Later compression/converter behavior remains untested.

The existing parser catalog was extracted from the Phase 4 **ARMv7** library.
Its hash is retained as descriptor provenance, not mislabeled as the active
ARM64 binary. The live method and field bytes agree with that known descriptor.
`first_rpc.json` explicitly records both binary identities. The raw run remains
under `analysis/live-transport/runs/client-unblock-20261014-0314`; published
capture JSON is copied here without changing wire bytes.

Device log time was approximately 2.88 seconds behind host wall time. The table
labels clocks explicitly; no fallback interval subtracts one clock from another.

## Comparison with Phase 4

The first probe, LE32/LE16 framing, method-2 branch, empty fresh-connection auth
fields, and natural TCP retry agree with the static reference. The active branch
is now measured: direct connect_server with encryption disabled. Nine one-byte
retries are additional authoritative live evidence; they are not 22-byte repeats.
The post-capture connection failure follows the passive probe closing TCP and is
not evidence that the original retry branch falls through prematurely.

No broad ARM64 transport reanalysis was necessary. ARM64 Ghidra was used only
for loader/config initialization after the failed document-XML experiment. The
ELF unwind importer looped on metadata, so bounded raw-byte Ghidra analysis was
used. Address claims are confined to the first executable segment where file
offset equals ELF virtual address. Native analysis limitations are documented in
`native/README.md`; runtime marker evidence establishes the usable mechanism.

## Cleanup and next step

MSW is stopped and no listeners remain on 22104. The original loose neox.xml
hash was restored. All 21 document files match the pre-test backup byte for byte.
The test-created agreement file was removed and setup_config restored. Every
temporary marker/override/server-list/screenshot file on device was removed.
APK, OBB, updater script.npk, and res.npk hashes remain unchanged. Normal runtime
logs are retained; MuMu was already running at task start and remains running.
No development override is intentionally left staged. See [cleanup](cleanup.json).

Phase 5B's exact next step is a **matched-build session compatibility audit for
the observed unencrypted connect_server branch**, including the known
ConnectReply descriptor and native method table, before designing any response
experiment. Nothing in this task implements those replies. See
[Phase 5B readiness](phase5b_readiness.md).
