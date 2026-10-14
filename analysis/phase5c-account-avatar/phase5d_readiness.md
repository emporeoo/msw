# Phase 5D boundary

Phase 5C is complete: the real ARM64 client accepted its first server-initiated
AccountAvatar. Minimal creation is gate index 3, EntityInfo.type.index=1222445948
(sint32 ZigZag), a unique canonical 12-byte ObjectId ID, and info=80 (MessagePack
{}). routes omitted. No UID, region, name, profile or SDK init field is required.
The live ID was 4d5357354341434330303031.

Original constructor, init, creation callback, registry insertion and proxy were
observed. received_seq became 1; genv.account/player stayed absent; gate remained
CONNECTED in LOGIN; no next RPC/TCP bytes arrived in 15 seconds. This is creation,
not promotion or authenticated login.

Exact next step: audit matched ARM64 entity_message/become_player and active
SDK/UID-region prerequisites before a bounded promotion experiment. See
become_player_readiness.md. The guest-error development hook establishes no SDK
identity, and UID-based region lookup fails. Do not guess session/profile fields,
weaken region checks or begin TryLoginGame handling.

Reuse account-observe and the proven selected-server guard. Match native no-op
bytes 8f000006, not normalized CPython 64000053. Observation wrappers retain
original methods across KCP-to-TCP fallback. Require fresh CONNECTED/class/empty
registry evidence before one creation. Keep the same compressor for subsequent
frames. Do not reset zlib between RPCs.

All 21 original document hashes match; original neox.xml is restored. MSW,
gateway, logcat and bounded Ghidra process stopped; MuMu remains running. No
development file remains on device. Re-stage only after a fresh backup. Raw
logs/backups and the no-entity preflight are preserved under ignored private/.
