# Phase 4 versus runtime observations

Phase 5A is incomplete. An absence of packets before SDK completion cannot
disprove transport predictions. Synthetic fixture results do not count as runtime
confirmation.

| Phase 4 expectation | Runtime evidence | Status |
| --- | --- | --- |
| Formal g104na HTTPS server.list | Installed client logs that exact URL | Confirmed on this build |
| Native document server_list append | Valid server list becomes [18, 950104] after staging | Confirmed loaded; gate not selected |
| Actual document path unresolved | Native engine/launcher paths and accessible Documents directory | Resolved for this installation |
| Distinct selectable row, single gate pool | pub dev row is valid; SDK blocks manual selector | Partly confirmed |
| APK rebuilding may be avoidable | Unchanged original APK/OBB installed; hook loaded | No rebuild used; transport still unproven |
| Initial UDP is 01 plus 21 zeros, 22 bytes | No real UDP received | Untested |
| KCP timeout leads TCP fallback | No client transport initiation | Untested; timing unavailable |
| LE32/LE16/protobuf framing | No real TCP received | Untested; parser passed synthetic validation |
| First method 0 seed_request or 2 connect_server | No real frame captured | Untested; branch unknown |
| Active packaged encryption/zipped flags unknown | SDK blocked before first RPC | Still unknown |

No wire mismatches were observed. Two scope differences affect the eventual test:

1. Phase 4 native evidence is ARMv7; this MuMu installation selects ARM64. Exact
   installed library hash is recorded, and it matches the original ARM64 APK
   member. Do not silently equate the two binaries or their descriptors.
2. The unmodified original installation required its built-in resource updater
   before entering the login UI. Runtime script version is 3.23.1327, compared
   with the previously inspected original 3.23.1293. Embedded traceback filenames
   retain older build paths, so those strings alone do not prove active version.

An additional pre-transport dependency is now observed directly: the fresh
Google-play SDK guest path responds with service shutdown; server selection
invokes SDK login. Valid HTTP discovery does not by itself permit ConnectGate.

The original recovered parser recognizes gbform rows, while the inspected original
RefreshLoginServerEntry normal selection conditions do not admit that type. The
test used pub and the installed build admitted 950104. This is a selection caveat,
not a live protocol mismatch. The existing 7758521 document switch bypasses a
manual-selection restriction but does not bypass the SDK login condition.
