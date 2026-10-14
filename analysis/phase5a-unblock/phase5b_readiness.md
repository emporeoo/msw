# Phase 5B readiness

Phase 5A is complete: harmless loader marker, narrow SDK continuation, stable
950104 selection, original ConnectGate, real 22-byte probe, natural KCP timeout,
TCP fallback, and complete first connect_server RPC are all recorded.

The exact next step is a matched-build session compatibility audit for the
**unencrypted connect_server method-2 branch**. Establish the active ARM64 gate
method table and ConnectReply field/enum compatibility with the known Phase 4
catalog. Trace the current connect-reply callback and any compression/session
converter activation before designing a bounded response experiment.

The first RPC is plain protobuf and runtime explicitly disables encryption. This
does not establish later compression flags, successful connect-reply handling,
the encrypted seed API, or an authenticated account. The catalog SHA in the raw
parser output belongs to ARMv7 analysis and must retain that provenance.

Use this capture as the authoritative initial wire fixture. Preserve the new
one-byte UDP retry evidence. Do not begin by inventing SDK fields or assume the
24-character transport deviceid is a validated account identity. Development
hooks are currently removed and must be deliberately staged for any future test.

No seed_reply/connect_reply, entity creation, login success, AccountAvatar,
PlayerAvatar, lobby, or matchmaking implementation is included in this task.
