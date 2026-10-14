# Native login evidence

Target: `libclient.so`, ARMv7 ELF, SHA-256 `08cbbe407ac2bb579d2993157ecefe748e03a1311a55da99e81064fd67a2c5e9`, Ghidra image base 0x10000. Addresses below are Ghidra addresses, not unrebased ELF offsets. This phase queried Ghidra read-only.

| Address | Function/evidence | Conclusion |
| --- | --- | --- |
| 011df4b0 / 011df4a0 | dispatch_rpc_forward / rpc_handler_wrapper.dispatch_rpc | Python args sliced after handler/name; forwarded through current native service |
| 0123b794 | gate rpc_service.dispatch_rpc | Looks up dispatch name in native method map and invokes tuple handler |
| 004be8c4, 004beafe | _INIT_657, send_connect_server string xref | Registers gate dispatch map; xrefs include native send function at 004beb16/004beb26 |
| 011c746c | async_kcp_connection.do_connect | Native socket connect and initial direct 22-byte UDP sync |
| 011c7688-011c76ae | disassembly_kcp_connect | Zeroes 21 tail bytes, sets byte 0=1, sends length 0x16 |
| 011c82f4 / 011c903c | handle_connect_1 / handle_connect_2 | 02 reply, incremented 03 echo, 04 completion recognition |
| 011f4720 / 011f49c4 | compiled kcp_server sync_1/sync_3 handlers | 21-byte cookie/challenge reply; validation and 04 completion; not a replacement server implementation |
| 01236d5c / 01236dbc | send_seed_request / send_session_key | Empty protobuf Void; wraps supplied bytes in EncryptString |
| 01236ff4 / 0125c9a8 | send_connect_server / IGateService_Stub.connect_server | Five tuple arguments mapped to protobuf type/device/entity/auth/destination, index 2 |
| 012378b0 | send_entity_message | Entity ID, raw/index method, parameters, reliable flag into protobuf EntityMessage |
| 0128a4cc | rpc_channel.CallMethod | Native LE32 length, LE16 method index, protobuf, converters, virtual native write |
| 0128c2b0 / 0128c290 | rpc_request_parser.parse / rpc_request.size | Four-byte length parser; size directly reads native uint32 |
| 01289ff0 / 0128a29c | handle_data / on_request | Inverse transforms, partial request parsing, service method descriptor lookup and protobuf parse |
| 0123b044 | queued gate call_method | Defers callback via service_manager when necessary |
| 0123a77c / 0123a858 | create_entity / boost Python helper | Converts raw string, index int, id bytes, info bytes for Python create_entity |
| 0123a3f8, 0123a41a | seed_reply and seed extraction instruction | Reads 64-bit scalar at request +0x10; calls longlong conversion helper, whereas Python expects seed.seed |
| 01166d60 / 011715d0 | init_packer / init_unpacker | Native MessagePack extension entry points imported by the recovered cmsgpack wrapper; fallback source also inspected |
| 0117cfb0 / 011fc070 | async_add_timer / async_timer_manager.add_timer | Timeout is a double delay passed by TimerProxy; native integral/fractional timer construction |
| 01289c28 / 0120772c | enable_encrypter / arc4_crypter | Two independent ARC4 converter directions |
| 01289998 / 0129b874 / 0129b9dc | enable_compressor / zlib constructor/compress | Stateful zlib, output flush mode 2 |
| 0128c130 / 0128bfbc | converter output/input | Compress then encrypt; decrypt then decompress |
| 01252640 / 012076ec / 0129cbe4 | server session_key / login RSA wrapper / public encrypt | Compiled server expects RSA decryption, public encrypt padding argument 4. Active client-side RSA wrap not identified |
| 01258a68 -> 01e120e5 | native client gate descriptor, size 0x65f | Authoritative native service order differs from Python schema |
| 0125fc08 -> 01f41cc8 | native common descriptor, size 0x878 | Protobuf message field/type definitions used for frame examples |
| 00efc530 case 3 / 0100176c | archive reader / fixed EXPK RC4 PRGA | Config archive compression is Oodle after EXPK transform; config values unresolved |

Every substantial decompilation is saved as `native/decompile_<address>.json`; related instruction pages, call graph and xref outputs are saved beside them. Decompiled C sometimes shifts `this` and argument labels and omits template arguments. Claims about header bytes and create/seed callback types use instruction/helper evidence as well as pseudocode.

Example normalized pseudocode, explanatory only:

```c
// CallMethod, from serializer and ARM instruction evidence
write_native_u32(0);
write_native_u16(method_descriptor_index);
serialize_protobuf(request);
backpatch_u32(total_bytes - 4);
apply_enabled_output_converters();
native_connection_write();
```

```c
// Initial KCP connect, confirmed ARM stores at 011c7688 onward
unsigned char sync1[22] = {1};
direct_udp_send(sync1, 22);
```

Direct binary descriptor extraction is implemented in inspect_assets.py with ELF program-header mapping and a checked rebase. It rejects a wrong descriptor name; it does not execute any ARM instructions. Packed configs and descriptor files are derived copies inside analysis/protocol-login. No original file is rewritten.
