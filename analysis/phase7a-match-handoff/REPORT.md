# Phase 7A: online match allocation and combat handoff — complete

The persisted guest (aid 2 / role_guid 2 / MAS 4) went from HallUI through the original
online vs-computer flow — team creation, RequestMatch, match found, confirmation, combat
assignment — and the real client opened a **new TCP connection to the allocated combat
gate**, sending its first `connect_server` frame. That packet was captured unanswered.
**Phase 7A is complete.** No combat server, combat reply or synchronization was implemented.

## Selected path

HallUI -> MATCH -> **PvE Clash -> Easy** (UI mode 121, match 6 `COM5V0`, MatchProto type 3)
-> team UI "5V AI" -> Match -> FIND MATCH -> Accept. It is the smallest visible
server-allocated path: one human, computer enemy by mode definition, no rank/room/invite/
progression state. Every visible online mode requires a server team first. Candidates and
rejections: [online_paths.md](online_paths.md), [checkpoint 01](checkpoints/01-online-path-selection.md).

## Contract (all CONFIRMED by source and live acceptance)

| Order | Direction | RPC (index) | Payload |
|---|---|---|---|
| 1 | C->S | team_CreateTeam (1200695837) | `{mode_id:121, invite_list:[]}` |
| 2 | S->C | team_EnterTeamResult (1576973610) | ret 0, err_msg '', group_data (leader = self, 1x5, member slot 0) |
| 3 | C->S | RequestMatch (336729417) | `{match_id:6, match_args:{version:'1', combat_setting:{can_watch:F, can_play_local:T}, match_setting:{}}}` |
| 4 | S->C | RequestMatchResult (1228862504) | ret 0, match_id 6, leader_guid self, estimated_time 0, need_match T, need_confirm T, params {} |
| 5 | S->C | MatchSuccess (1680144567) | map_guid, start_tick 0, confirm_info `[[PackConfirm(self)], []]` |
| 6 | C->S | ConfirmMatch (254487820) | `{map: map_guid}` |
| 7 | S->C | ConfirmMatchResult (185209989) | ret 0, confirm_player self, map_guid |
| 8 | S->C | CombatGameStart (2032088632) | `combat_info {subid:1, gate_ip:'192.168.1.42' (msgpack bin), gate_port:22105}` |
| 9 | client | +1000 ms: new `AsioUdpGateClient(is_combat=True).start_game(10,'game_1', player.id, udid)` | TCP to 192.168.1.42:22105 |
| 10 | C->S (combat gate) | **IGateService.connect_server (2)**, plain | NEW_CONNECTION, fresh deviceid, entityid `MSWLOGIN0001`, authmsg udid (16 B, redacted), dstn `game_1` |

Requests use gate 3 EntityMessage on PlayerAvatar `4d53574c4f47494e30303031`; callbacks are
gate 5 typed CLIENT_STUBs with named MessagePack arguments on the same persistent zlib stream.
Full map with FSM effects and failure paths: [match_dependency_map.md](match_dependency_map.md);
exact frames: [response_catalog.json](response_catalog.json); 182-request / 34-method catalog
across the three runs, classified HALL/GROUP/MATCHING/ALLOCATION/GAME SERVER/TELEMETRY:
[request_catalog.json](request_catalog.json).

## First combat packet

TCP (no UDP/KCP probe: `USE_KCP=False` from the hall's earlier fallback), accepted 1.054 s
after CombatGameStart; one 74-byte chunk = one plain frame:
`46000000 0200 1000 1a18 <24-char deviceid> 220c 4d53574c4f47494e30303031 2a10 <udid> 3206 67616d655f31`.
`enforce_encryption=False`, `zipped_enable=1` (persistent zlib would follow, as on the hall).
Same framing and ConnectServerRequest descriptor as the hall gate. No further bytes in 20 s;
the hall connection stayed connected and active. [first_combat_packet.json](first_combat_packet.json),
[combat_endpoint.json](combat_endpoint.json), [checkpoint 05](checkpoints/05-first-combat-packet.md).

## Attempts (3 live)

- **passive-01** — no match replies. First request team_CreateTeam captured (order 40,
  source stack mode_select_room -> hall_scene.CreateGameByMode:317). GROUP FSM edge stays
  pending; re-entry prompt; no automatic retry.
- **handoff-02** — full chain. Team UI, matching, FIND MATCH panel, confirm and
  CombatGameStart all accepted. Client then **aborted natively** 3 ms after combat
  `TcpClient2.async_connect` (Scudo: misaligned free of 0xfffffffe). Cause: `gate_ip` sent as
  msgpack str arrived as Python 2 `unicode` (client unpacks with `encoding='utf-8'`), while the
  client framework packs `str` as msgpack bin.
- **handoff-03** — the one change: `gate_ip` encoded as msgpack bin -> client `str`.
  Combat TCP connection and first frame captured. Stop.

[attempts.json](attempts.json). No random field variation.

## Implementation

New modules in `server/dev_gateway/`, opt-in via `--match-stage {passive,team,request,confirm,handoff}`:
`room.py` (one-human team, modes 121-123 only), `matchmaking.py` (request decoding,
idempotent request/cancel), `allocation.py` (map, confirmations, `CombatEndpoint`),
`match_experiment.py` (callback encoding/wiring on top of the Phase 6C practice profile),
`combat_capture.py` (passive UDP/TCP listener on `--combat-port`, default 22105, never replies).
`server.py` gains the two options (match passed by keyword; historical call shape intact).
All match state is in memory and cleared on disconnect; nothing persisted. No bots, ranking,
rewards, inventory, social state or tokens fabricated; group/map IDs are project routing handles.
No `combat_gateway` service yet — justified only now for Phase 7B.

Tooling: `dev-overrides/prepare.py match-observe` + `src/match_observe.py` (read-only: samples
status/group/combat gate, wraps connect_combat and `_connect_server`, logs udid only as
length/sha256). Analysis tools here: `audit_sources.py`, `extract_modes.py`, `rpc_names.py`,
`device_session.py`, `release_promotion.py`, `publish.py`, `secret_audit.py`, `run_tests.py`.

## Tests, regression, cleanup

**120/120 tests pass** (102 historical + 18 new in `test_match.py`), all 11 historical test
sources unchanged by hash ([tests.json](tests.json)); suite run before every live response
change. Coverage: indices, binary-key decoding, malformed input, mode validation, team/request
idempotency, cancel/leave, membership, confirm/handoff ordering, per-stage response limits,
endpoint validation, gate_ip bin encoding, shared zlib stream across all split points,
passive capture socket test (KCP probe + plain frame + following zlib frame, zero replies), CLI.

Persistence: one account/player 2, profile/timestamps/migrations identical to Phase 6C
([after-db.json](after-db.json)). Practice and hall code paths unchanged.

Cleanup ([cleanup.json](cleanup.json)): client/gateway/watchers stopped; 113 document hashes,
neox.xml, APK/OBB/native/NPK hashes verified; overlay/server_list/local files removed;
PostgreSQL stopped with data and guest credential retained; 22104/22105/55432 free; MuMu
running. Residual: original crash handler's minidump from handoff-02 in app-private storage
(not removable without root). Secret audit: 536 publishable files, 0 matches
([secret_audit.json](secret_audit.json)); raw captures stay in ignored `private/`.

## Confidence

CONFIRMED: path, all eight hall RPC contracts, FSM transitions, endpoint fields, TCP transport,
first frame decoding, hall stays connected. INFERRED: root cause of the handoff-02 abort
(differential proof only), `subid` as combat service id. UNKNOWN: ConnectCombatSuccCb
sender/verify code, real AI fill policy, KCP behaviour on a fresh process with USE_KCP=True.
[unresolved.md](unresolved.md).

## Next

[phase7b_readiness.md](phase7b_readiness.md): bounded combat-gate session — connect_reply on the
combat stream, ConnectCombatSuccCb audit, stop at the first `CombatService.PlayerLoginCombat`.
