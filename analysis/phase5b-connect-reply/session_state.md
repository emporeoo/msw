# Unencrypted connection and converter state

The installed library hash and descriptor identities are recorded in
`arm64_method_table.md`. The unused seed/RSA/ARC4 handshake was not implemented.

The first passive Phase 5B audit measured:

```text
gate_created enforce_encryption=False encrypted=False zipped_enable=1
compressor=False sessionseed=None status=1 con_type=0 login_step=3 stage=0
```

This is an important refinement of Phase 5A: the first request is plain, but the
next transport bytes must use compression. The original `_connect_server` sends
the request, then calls `enable_compressor(True)` when `zipped_enable` is truthy.
The connect_reply callback itself does not enable a converter or negotiate a key.
It assigns the received type and invokes the registered connection-reply callback.
Entity lookup occurs only for RECONNECT_SUCCEEDED, not CONNECTED.

ARM64 `rpc_channel` starts with zero converter pointers. The explicit compressor
API constructs a `rpc_convertor` and a zlib compressor. Constructor defaults are
window bits 12 and memory level 5. The deflate call uses compression level -1,
method 8, those two parameters, and strategy 0. Inflate uses window bits 15.
Compression flushes with mode 2, Z_SYNC_FLUSH, retaining the stream for later
traffic. Compression covers the entire LE32/LE16/protobuf frame.

Accordingly, the gateway reads the first request as plain framed protobuf. It
creates independent persistent deflate/inflate state for subsequent traffic,
sends one compressed connect_reply and inflates later client traffic before
framing. There is no extra length prefix around the compressed stream. No key,
token, nonce, sequence field or crypto-session exchange belongs to this reply.
Normal RPC/channel objects already exist; compressor objects are allocated after
the request. `sessionseed` stays None and `encrypted` stays false on this branch.

The initial audit's TCP retry was blocked by a development guard that compared
server-row object identity. A discovery refresh replaced that row while retaining
server 950104 and its sole endpoint. The guard now checks selected server number
and exact gate pool, as well as the same endpoint and scoped SDK condition.
This is a development-hook correction, not a protocol response retry.

Synthetic plain frame: `0400000002001001` (8 bytes).
Synthetic zlib wire stream: `4889626160606062106004000000ffff` (16 bytes).
Persistent inflate recovers exactly the plain frame; the stream does not terminate.
The 4889 header is ordinary zlib, not an RPC converter marker or session wrapper.

The final live measurement and acceptance result are recorded in REPORT.md and
post_reply_capture.json. Static branch evidence alone is not treated as acceptance.
