# Initial wire format

## Confirmed layers

1. Default KCP UDP transport, with a custom 01/02/03/04 connect handshake. TCP is a separate supported path. Neither is established just because a UDP datagram arrives.
2. Optional native stream transforms: zlib compression then ARC4 encryption on output; decrypt then decompress on input. The converter processes the entire framed RPC stream, including the length and method index. Config activation is unknown.
3. Gate RPC: `uint32 little endian N | uint16 little endian service_method_index | Protocol Buffers payload`, with `N=2+payload length`, excluding its own four-byte prefix. Native writes host-memory integers on the confirmed ARM little-endian binary. No per-request sequence ID or checksum appears in this gate frame.
4. Entity payloads place MessagePack in protobuf `EntityInfo.info` or `EntityMessage.parameters`. Protobuf fields use their descriptor wire types; payloads are not one giant MessagePack array. RPC method indices are service-local and direction dependent.

Framing evidence: `rpc_channel.CallMethod 0x0128a4cc` writes four zero bytes, then the native descriptor method index as two bytes, serializes protobuf, and backpatches total minus four. `rpc_request_parser.parse 0x0128c2b0` consumes four length bytes then that many body bytes; `on_request 0x0128a29c` requires body length >=2, consumes the two-byte index and parses the request protobuf. Disassembly and pseudocode are saved in `native/`. Length handles partial/concatenated stream input; do not assume one datagram equals one gate frame.

## Transport handshake

`do_connect 0x011c746c`, instructions `0x011c7688-0x011c76ae`, constructs `01` plus 21 zero bytes and directly calls the UDP send helper with size 0x16. This is the first native network payload, before seed/connect-server RPCs.

`handle_connect_1 0x011c82f4` requires 0x15-byte reply and first byte 02. It changes byte 0 to 03, increments the four-byte value at offset 0x11, and sends 0x15 bytes. Native server `handle_kcp_sync_1 0x011f4720` builds a 02 reply with clock bytes at 1-8, source address/port cookie at 9-12, zero at 13-16, random integer at 17-20. Cookie/clock verification details in server sync_3 are not fully normalized; treat those fields as opaque unless implementing the observed native algorithm later.

`handle_connect_2 0x011c903c` recognizes first byte 04 for 1-byte or 20-byte packets; a >=24-byte branch feeds KCP and also signals connection readiness. The compiled native server sends a 20-byte 04 buffer and an additional 1-byte marker. That is enough to identify traffic and plan a handshake observation, but not a complete portable KCP implementation. Its custom multiplexing, conversation configuration, redundancy extensions, retransmission and checksum details remain unresolved. Do not install an off-the-shelf KCP endpoint and assume compatibility.

## Service IDs and entity method IDs

The native client gate descriptor at Ghidra `0x01e120e5` is 1631 bytes; native common descriptor at `0x01f41cc8` is 2168 bytes. Those are ELF-backed bytes with Ghidra rebase 0x10000, decoded without loading either binary or recovered modules. They differ from the Python descriptors. Full field types and native method order are in `native_descriptors.json` and `message_catalog.json`.

Initial C->S gate indices: seed_request=0, session_key=1, connect_server=2, entity_message=3. Initial S->C: seed_reply=0, session_key_ok=1, connect_reply=2, create_entity=3, destroy_entity=4, entity_message=5. NEW_CONNECTION is enum **0**; CONNECTED reply is **1**. Gate index 5 and entity TryLoginGame hash are unrelated namespaces.

Entity names use RpcIndexer: `MD5(name + salt)` last four digest bytes interpreted big endian, high sign bit cleared. Both salts initially are ASCII `0`. See [17c141ab.py:30](D:/projects/superwar/recovered-client/original/py/17c141ab.py:30) and `rpc_indices.json`. Protobuf `Md5OrIndex.index` is **sint32**, so serialize positive index with zigzag `index*2`. Its default is -1. If index <0, the field named `md5` carries the **raw name** in this active path. It is not necessarily an MD5 digest. Using raw entity_message causes an additional client `set_send_rpc_salt` request before the desired method. Prefer confirmed salt-0 indices for a minimal synthetic response candidate.

Entity IDs use BSON ObjectId: 12 binary bytes on the wire; `deviceid` is `str(ObjectId())`, normally 24 ASCII hex characters. UUID support exists in IdManager but is not the selected implementation ([c62300e0.py:76](D:/projects/superwar/recovered-client/original/py/c62300e0.py:76), [c62300e0.py:115](D:/projects/superwar/recovered-client/original/py/c62300e0.py:115)).

## MessagePack and encoding

Observed serializer call is `cmsgpack.packb(parameters, use_bin_type=True, default=msgpackext)`; decode uses `encoding='utf-8', ext_hook=ext_hook` ([947ac97c.py:127](D:/projects/superwar/recovered-client/original/py/947ac97c.py:127), [2a773c5f.py:443](D:/projects/superwar/recovered-client/original/py/2a773c5f.py:443)). The recovered cmsgpack module imports native `_packer`/`_unpacker` and falls back to `msgpack.fallback`; packb is `Packer(**kwargs).pack(o)` ([1a5e98be.py:5](D:/projects/superwar/recovered-client/original/py/1a5e98be.py:5)). The fallback implementation confirms smallest fitting signed/unsigned integer encodings and big-endian multibyte values, byte strings using bin c4/c5/c6 with use_bin_type=True, Unicode encoded UTF-8 using str headers, and empty map byte 80 ([db2a3cac.py:574](D:/projects/superwar/recovered-client/original/py/db2a3cac.py:574), [db2a3cac.py:767](D:/projects/superwar/recovered-client/original/py/db2a3cac.py:767)). The actual native extension import branch has not been observed. Exact chosen runtime types must be captured; dictionary iteration does not guarantee a stable field order. Python 2 literal keys in TryLoginGame are byte strings and can therefore be bin-encoded keys, not merely Unicode str keys.

Extension 42 is ObjectId text, 43 combat-unit guid, 44 packed scaled vector, 47 combat-member guid. They are not needed for an empty AccountAvatar map; unsupported objects become repr(obj). RPC parameter maps use decorator names; an alternate positional convention is `{'_': [...]}`. `become_player` has no arguments, so empty bytes or empty map reach it. `TryLoginGameResult` expects keys `code`, `kwargs`; `RefreshLoginEntry` expects `entry`, `gs`, `cid`, `pid`, `is_new` ([7bee0c97.py:11](D:/projects/superwar/recovered-client/original/py/7bee0c97.py:11), [1f09877d.py:33](D:/projects/superwar/recovered-client/original/py/1f09877d.py:33)).

MessagePack empty map `80`, positive small ints, booleans and variable-length bytes agree with the inspected fallback source. Examples using that syntax are synthetic reconstruction, not proof of what a particular runtime dictionary serializes byte-for-byte.

## Encryption and compression boundaries

Native `enable_encrypter 0x01289c28` constructs separate ARC4 crypters for output/input. No nonce/MAC is visible in the clear RPC framing. ARC4 state is retained by the converter; stream reset/drop details still require inspection if enabling it. `enable_compressor 0x01289998` constructs zlib compressor state. `zlib_compressor.compress 0x0129b9dc` flushes with mode 2; constructor initializes zlib/deflate state and inflate window 15. This is a stream transform, not evidence that each packet is an independent zlib file.

Python key construction: 16-64 random padding bytes at each end; key is SHA digest of 32 random bytes, included in protobuf SessionKey with server seed. Native seed callback instead passes integer to a wrapper expecting `.seed`; native send_session_key copies supplied bytes into EncryptString, while compiled server decrypts with login_key_encrypter/algorithm_rsa. RSA public encrypt uses padding value 4 at `0x0129cbe4`. **Client-side RSA wrapping is not confirmed in this path.** Active config cannot be inferred from this inconsistency.

## Annotated examples

All clear gate frames below are before optional transforms and before KCP wrapping:

```
02 00 00 00 | 00 00              # seed_request, empty protobuf Void
04 00 00 00 | 00 00 | 08 01      # seed_reply with illustrative seed=1
04 00 00 00 | 02 00 | 10 01      # connect_reply: field 2 enum CONNECTED=1
```

`packet_examples.json` also gives complete synthetic connect_server, indexed AccountAvatar creation and promotion frames. Their annotations identify chosen test ObjectId/device bytes, omitted fields and preconditions. No account credentials or production capture is included. There is no proposed success response with invented profile data.
