# Runtime 3.23.1327 versus Phase 4

| Finding | Phase 4 evidence | 3.23.1327 live evidence | Assessment |
| --- | --- | --- | --- |
| KCP first | ARMv7 static native analysis | No gate attempt reached ConnectGate | Not confirmed against ARM64 runtime |
| Initial probe | 22 bytes: `01` + 21 zero bytes, ARMv7 static analysis | No real UDP packet | Not confirmed live |
| TCP fallback | ARMv7 script/native path analysis | No gate attempt or TCP connection | Not confirmed live |
| Outer RPC frame | LE32 body length, LE16 method index from Phase 4 native analysis | No RPC captured | Not confirmed live |
| First RPC | `seed_request` (0) or `connect_server` (2), depending on config | No RPC captured | Unknown |
| Encryption/session branch | Active config and session transforms unresolved | No handshake/request captured; active config remains unavailable | Unknown |

The installed script patch has no changed `login_stage`, channel/auth, server-selection, gate or session wrapper. Seven changed indirect control modules were recovered and their login enums, relevant switch flags and generic prompt functions were compared with the older source. No material change to the SDK barrier or server-selection rules was found. That does not verify the active ARM64 native semantics or the package loader's precedence.

The Ghidra MCP still has the ARMv7 program selected and cannot switch programs through its exposed tools. Do not report ARMv7 addresses as ARM64 results. Phase 4 findings remain historical static evidence pending a real Phase 5A capture and matched ARM64 analysis.
