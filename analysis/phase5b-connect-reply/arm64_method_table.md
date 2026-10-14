# Matched ARM64 gate protocol

Source: `extracted-apk/lib/arm64-v8a/libclient.so`, SHA256
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.
ADB independently confirmed the installed library has that hash.

The existing GUI MCP program is ARMv7 and was used only to identify that mismatch.
A separate Ghidra AARCH64:LE:64:v8A project was created for this audit. The ELF
importer had previously failed on unwind metadata, so `inspect_arm64.py` maps
both PT_LOAD segments to their ELF virtual addresses, zero-fills BSS, and resolves
defined-symbol and relative relocations at image base zero. Imported PLT entries
are named, and exception-resume/stack-failure stubs are marked nonreturning.
Only the bounded functions below were disassembled and decompiled. Symbol-table
function ranges were installed as metadata; broad autoanalysis was disabled.

The mapped-image hash is
`cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c`.
This is a derived analysis image, not the installed library hash. Mapping and
relocation counts are in `native/mapping.json`; original code bytes are unchanged.
Ghidra MCP queried this separate program through a local headless backend, with
program identity and raw tool results preserved under `native/mcp_*.json`.
All addresses below are ARM64 ELF virtual addresses at base zero.

| Evidence | ARM64 address | Result |
| --- | --- | --- |
| client_gate.proto descriptor | 0x1f8ae38, 1631 bytes | Native method order |
| common.proto descriptor | 0x1f8baa8, 2168 bytes | Request/reply fields and enums |
| IGateClient::CallMethod | 0x13eed80 | Method 2 selects virtual slot +0x40 |
| IGateClient_Stub::connect_reply | 0x13ef4cc | Descriptor method array +0x70, index 2 |
| mb_gate_client::connect_reply | 0x13be484 | Calls Python with type, entityid, extramsg only |
| ConnectServerReply::IsInitialized | 0x13f52c0 | Requires presence bit 1, field 2 type |
| rpc_channel constructor | 0x1428184 | Converter pointers initially zero |
| rpc_request_parser::parse | 0x142b6b4 | Four-byte body length, partial stream support |
| rpc_channel::on_request | 0x1429040 | Reads uint16 index, parses protobuf, dispatches method |
| rpc_channel::CallMethod | 0x14292ec | Writes uint32 length, uint16 index, protobuf, transforms |
| rpc_channel::handle_data | 0x1428d00 | Inverse transforms precede frame parsing |
| rpc_channel::enable_compressor | 0x14285cc | Allocates zlib converter when requested |
| rpc_channel::enable_encrypter | 0x14288c0 | Separate explicit API, unused in the live branch |
| zlib_compressor constructor | 0x143e934 | deflate default level, window 12, memory 5; inflate 15 |
| zlib_compressor::compress | 0x143eb50 | Stateful compression followed by flush mode 2 |
| rpc_convertor::handle_input_data | 0x142b308 | Decrypt if enabled, then inflate |
| rpc_convertor::handle_output_data | 0x142b4c4 | Deflate, then encrypt if enabled |

Native client method order: 0 seed_reply, 1 session_key_ok, **2 connect_reply**,
3 create_entity, 4 destroy_entity, 5 entity_message, 6 chat_to_client,
7 reg_md5_index, 8 notify_message, 9 notifylist_message.

Native service order: 0 seed_request, 1 session_key, **2 connect_server**,
3 entity_message, 4 service_message, 5 remote_message, 6 reg_md5_index,
7 notify_message, 8 notifylist_message.

Both descriptor blobs are byte-identical to the Phase 4 native dumps. The Python
ConnectServerReply message is identical too. The Python gate service still omits
the native additional methods, so it is not the complete wire method catalog.

The normal stream frame is `LE32(2 + protobuf_length) | LE16(index) | protobuf`.
No sequence, channel, flag, converter marker, token, or session field is added to
this frame. The native channel argument selects internal parser/converter state;
it is not a wire header. TCP adds no application wrapper. After connect_server,
the live zlib converter transforms the whole frame, including its length/index.

See `native/final-protocol.txt` and `native/compression.txt` for instructions and
pseudocode. Exploratory unbounded exports are superseded by these final exports.
