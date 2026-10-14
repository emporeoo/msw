# Unresolved questions and limits

| Question | Current evidence | Required next evidence |
| --- | --- | --- |
| Actual installed package/build and loaded original/overlay/native combination? | Source metadata is global 3.23.1293; native ARMv7 hash recorded; revival metadata differs | Installed file hashes, script version and runtime package/build |
| Historical or actual selected gate host/port? | HTTP row parser traced; no retained discovery body found in named config entries | Accepted discovery fixture/response and login_gate_info on test client |
| App document path and write access? | game3d.get_doc_dir used explicitly | Actual Android installation path/access; do not guess from package ID |
| Local config/overlay precedence and update survival? | Local row append and document NPK loader hooks exist | Demonstrate selected entry/loaded module/config after startup |
| Packaged encryption/compression flags? | Exact pub.conf/local_test.conf entries found, EXPK decoded, Oodle compression flag 3 confirmed | Decode 264-byte JSON with a compatible Oodle tool or read active values in later live experiment |
| Operational encrypted handshake? | Native seed_reply converts seed to longlong; recovered wrapper accesses seed.seed. Client native send wraps supplied SessionKey bytes; compiled server RSA decrypts | Matched active wrapper/native combination, preserved bytecode audit if needed, and observed session exchange |
| KCP transport details? | Exact 22-byte sync_1, 21-byte sync_2/3, 04 acceptance; native ikcp creation and custom server cookie | Complete stream/datagram demultiplexing, conversation/extension/redundancy/checksum handling and capture |
| Successful live TCP fallback? | Preserved bytecode jumps over final cleanup on both retry branches; recovered source indentation is misleading | Actual callback/order observation and a reachable TCP gate |
| Exact serializer runtime type and map ordering? | use_bin_type=True, UTF-8 decoding, ext hooks confirmed | Decoded request/captured bytes, including Python2 str vs unicode |
| Active salt after bootstrap? | Both salts start at 0; server set_send_rpc_salt can change outbound index | Observe selected salt; do not assume fixed index forever |
| Minimum successful PlayerAvatar profile? | Creation/init and ONLINE success bridge inspected; numerous components consume profile data | Separate bounded profile reconstruction after real gate/account request is observed |
| Live TLS compatibility of DNS route? | Recovered httplib/ssl wrappers use CERT_NONE; HTTPDNS retry can bypass ordinary DNS | Installed SSL branch, TLS negotiation and initial request success |

The static reference reports conditional branches as conditional. No client/server packet exchange was captured, no recovered game module executed and no installed client patched. Static byte examples are before optional transforms and are not complete KCP datagrams except the initial transport probe. No production endpoint was contacted.
