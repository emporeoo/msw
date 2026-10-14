# Phase 5C readiness

Phase 5B is complete: matched ARM64 schema and frame dispatch, measured zlib
transition, tested gateway, one live connect_server/connect_reply exchange,
original callback acceptance, 15 seconds of next-state observation, and cleanup.

There is **no next captured RPC**. The accepted gate remains in LOGIN with no
account/player, and the client sends no immediate request. The next boundary
must follow the server-initiated entity flow rather than inventing a client login
message. This is supported by existing source; no entity event was sent live.

Exact recommended next step: audit matched ARM64 `IGateClient.create_entity`
index 3, EntityInfo and Md5OrIndex encoding, and the **active 3.23.1327**
AccountAvatar initialization/promotion path. Recheck Phase 4's ObjectId/empty-map
candidate against the active build before any send. Establish which distinct
promotion event starts the real next request. Plan and test a bounded entity
creation experiment only after those requirements are supported.

Retain the verified transport boundary: connect_server is plain; zipped_enable=1
enables persistent zlib immediately afterward; connect_reply and later server
frames must use the same deflate stream. Encryption is disabled. Use a fresh
process to reset normal KCP-to-TCP fallback; dismiss an external Google chooser
before stopping/restarting MSW. The development row guard now tolerates discovery
object replacement while requiring server 950104 and the sole exact endpoint.

Current device state is clean. Restage the observation override deliberately and
make a fresh backup for a future experiment. The gateway presently closes after
one response and the observation boundary. Any future continuation must be an
explicit bounded change; it must not answer unknown RPCs automatically.

No account persistence, PlayerAvatar/profile, broad login, lobby, matchmaking or
combat should be introduced by the next audit. No encrypted seed API work is
needed unless new live evidence changes the branch.
