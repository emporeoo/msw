# Phase 7C-4 complete: authoritative selection and first loading request

Two live attempts completed the requested boundary with the retained player
aid=2, role_guid=2, region=4. The original visible HallUI -> Match -> PvE Clash ->
Easy -> Match -> Accept path was used. Captain America 1001 is authoritatively
locked, all nine temporary AI have valid heroes and confirmations, and the real
client entered online loading. Its first automatic loading request, opcode 486,
was captured and left unanswered. No map initialization 409, gameplay start 228,
battlefield entity creation, movement, or synchronization was implemented or sent.

202/202 tests pass. All 190 historical tests and their 16 source files remain
unchanged. Before/after SQL snapshots match exactly. Cleanup restores all 113
original document hashes and original package/config hashes; the guest and database
are retained. See tests.json, before-db.json, after-db.json, cleanup.json and
secret_audit.json for final checks. Raw packets, runtime logs and screenshots remain
under ignored private paths. The existing secret audit found zero raw-secret
matches in all publishable candidates.

## Source evidence and confirmation

24 active source modules were selected against a fresh installed script.npk and
the base archive. source_evidence.json records archive, blob, source and normalized
bytecode paths/hashes. Updated opcode, member, game-notify, visual-notify,
load-visual, load-scene, consts and HeroUnitProto modules were recovered from the
installed patch. Recovered game code was inspected as data, never executed on the
host. Existing matched native descriptors suffice; no Ghidra work, native transform
or binary patch was needed. audit_bytecode.py revalidated the misleading decompiler
branch in PlayerConfirmSelectHero: true confirmation jumps over cancellation.

Gate 7 NotifyPlayerConfirmSelectHero 1453 is:

```text
[BIN human_guid, INT 1001, BOOL true, INT 1453]
```

The replacement adapter validates the exact session owner, current hall player and
allocation, handed-off human/map/match identity, roster object, MAN type, role_guid,
active membership, server game SELECTHERO=2, period SELECT_HERO=3, unexpired 45-second
deadline, SELECT=1 status, nonzero already-selected equal hero, and BOOL true.
Only temporary member status changes to CONFIRM=2. Hero and hero_info stay 1001/{}.
No ownership, cosmetics, loadout, progression, selection or confirmation is saved.

Original path: hero_select_2svr_notify.NotifyPlayerConfirmSelectHero.RunNotify ->
HeroSelectComponent.PlayerConfirmSelectHero -> NotifyAll('NotifyConfirmSelectHero',
member, member.PackSelectHeroInfo()). The true branch records confirmation time;
AI can run optional forge operations. False confirmation only cancels when
can_change_hero permits it. Installed aitrain disables cancellation, so it is
rejected. Repeated confirmation does not create a second mutation/ack. The bounded
adapter disconnects invalid requests; original mismatched-hero handling instead
sends a 1405 correction. This is an explicit narrower development validation policy.

Exact 1406 is gate 8 IGateClient.notify_message, protobuf NotifyMessage field 1
bytes containing:

```text
[EXT47(member_guid),
 {BIN select_hero: INT 1001, BIN select_status: INT 2, BIN hero_info: MAP {}},
 INT 1406]
```

It is a one-way broadcast for one existing member, not a whole-roster update.
The payload has hero ID and hero_info, but no confirmation boolean, skin field or
timer. NotifyConfirmSelectHero.RunNotify unpacks member state, updates the selection
visual, and invokes the original UI handler. It does not change period immediately.
Completion is checked on the next selection-system update.

lock-01 enabled only the new human 1406. The original Lock Hero control produced a
real 1453. Runtime independently changed human status 1 -> 2, retaining hero 1001,
period 3 and the ten-member roster. The locked skin/model UI agrees. A healthy
connected sample proves this was authoritative, not the optimistic button change.
All AI remained unassigned; no loading began. loading-02 provides 39 further
healthy locked samples. See confirm_contract.json and live_state_evidence.json.

## AI policy and completed roster

All nine AI need heroes and confirmations. Both factions use the recovered normal
selection path. Eligibility is benefitaihero intersected with the public pool,
minus bans and forbidden duplicates. Same-faction duplicates are forbidden;
opposing factions may repeat. Source selection uses remaining primary lanes and
per-position lane preferences, falling back to lanes unused by humans, then other
eligible heroes. The installed lane table has 91 entries, extracted through AST
literal inspection by extract_hero_lines.py.

The deterministic replacement policy fixes lane preferences to [1,2,3,4,5] and
chooses the lowest eligible hero ID. Initial picks run 2 to 4 seconds after entering
SELECT_HERO, spaced 250 ms; each AI confirms 2 seconds after its pick. This chooses
valid outcomes within original 2 to 5 second timers. Random re-picks and production
seed/scheduler parity are not reproduced. Optional AI cosmetic/proficiency/talent/
summoner forging is deferred; empty hero_info and default client presentation are
live-proven sufficient for this loading boundary, not a claim of complete combat
loadouts. The bounded policy is intended for this one-human Captain America proof.

| Faction | Position | Member | Hero | Final status |
|---|---:|---|---|---|
| 1 | 1 | Existing human | 1001 Captain America | CONFIRM 2 |
| 1 | 2 | Temporary AI | 1002 Iron Man | CONFIRM 2 |
| 1 | 3 | Temporary AI | 1004 Hawkeye | CONFIRM 2 |
| 1 | 4 | Temporary AI | 1018 Cloak & Dagger | CONFIRM 2 |
| 1 | 5 | Temporary AI | 1013 Quicksilver | CONFIRM 2 |
| 2 | 6 | Temporary AI | 1001 Captain America | CONFIRM 2 |
| 2 | 7 | Temporary AI | 1002 Iron Man | CONFIRM 2 |
| 2 | 8 | Temporary AI | 1004 Hawkeye | CONFIRM 2 |
| 2 | 9 | Temporary AI | 1018 Cloak & Dagger | CONFIRM 2 |
| 2 | 10 | Temporary AI | 1013 Quicksilver | CONFIRM 2 |

Each AI emits an individual 1405 with status SELECT=1, then individual 1406 with
status CONFIRM=2. Both use EXT47 and packed hero state. No bulk shortcut, AI account,
PlayerAvatar, credential, ownership or SQL row is introduced. See ai_pick_policy.md,
ai_picks.json, hero_lines.json and final_selection_state.json.

## Selection completion and loading contract

BaseSelectHero.CheckPeriodFinish completes when all active members are confirmed
and cancellation is disabled, or on SELECT_HERO expiry. Source expiry can pick and
confirm remaining members. This milestone uses the all-confirmed path. The bounded
adapter still closes on missing human confirmation at expiry instead of fabricating
the real user action. It does not implement general expiry auto-selection.

DoIfPeriodFinished enters FINAL_PREPARE=4. Its exact 1402 payload is:

```text
[4, {BIN left_duration:20000, BIN exchange_hero_list:[],
     BIN vote_left_duration:10000}, 1402]
```

20 seconds comes from aitrain.prepare_time. The vote duration comes from the
default cancellation extension; non-ranked PvE has no cancellation vote. Hero
exchange is disabled, so the list is empty. Neither period 4 nor 5 carries
active_player_list. The client clears that list; the server retains its selection
active set. The selection UI stays visible during final adjustment. No extra
completion notification is necessary. Actual final preparation lasted 20.213585
seconds, including polling latency. It was not shortened.

On expiry, BaseFinalPrepare enters END=5. EnterNextPeriod sets the period, calls
BaseEnd.EnterPeriod, then sends NotifyUpdatePeriod. BaseEnd invokes StartLoading
inside entry. Therefore the source wire order is 225 first, then END 1402:

```text
[BIN pvp_5v5_match_pre_com, BOOL false, INT 1, INT 225]
[INT 5, {BIN left_duration:INT 0}, INT 1402]
```

225 is NotifyStartLoading on gate 8, same NotifyMessage byte wrapper. Parameters
are map_name, is_reconnect, this_faction. There is no roster, skin map, tick,
timestamp, loading timer or readiness list inside 225. It reuses 223 and the member
updates. Server StartLoading marks LOADING=3, stores a local start tick, and marks
AI progress 100. The human starts at 0. Client NotifyStartLoading names empty AI
from hero data, sets CombatGame.status=3 and client_step=LOADING=4, and schedules
LoadVisual.StartLoading. The original load steps open the VS UI and load local
scene/resources. Those client-owned loading operations are visible in evidence;
no server map-init 409 or battlefield entity notification was sent.

See periods.json, loading_contract.json, selection_completion.md and checkpoint 04.

## Exact live order and first loading packet

message_order.json contains every decoded combat message in loading-02, with UTC
timestamps and session/device service values redacted. The application sequence is:

1. Original connection, compressed CONNECTED, ConnectCombatSuccCb.
2. RequestCombatServerTime, PlayerLoginCombat, then 223 and 1400.
3. 1402 WAITING 1/0 ms, then SELECT_HERO 3/45000 ms for all ten GUIDs.
4. Automatic voice metadata and CombatPing remain unanswered.
5. Nine individual AI 1405 selections and nine 1406 confirmations on timers. The
   first confirmation occurs just before the ninth pick; each member's own order
   remains 1405 then 1406.
6. Original human Captain America tile -> 1452, then 1405. Original auxiliary
   1455 remains unanswered. Original Lock Hero -> 1453, then authoritative 1406.
7. All ten confirmed -> 1402 FINAL_PREPARE 4, full 20 seconds.
8. At 06:26:24.598213Z: 225 [map_name,false,1]. At 06:26:24.599533Z: END 1402.
9. At 06:26:24.632045Z: gate 7 NotifyPlayerLoadingPercent 486 [BIN human_guid, INT 0].
   This is 33.832 ms after 225. It is automatic and per-player, with no service
   route, callback or user action. It was decoded and left unanswered.
10. Dispatch freezes. A later original shopping-status 574 [null,false] is recorded
    and ignored during the observation tail. No further server message is sent.

The original expected handling of 486 is a one-way progress mutation, clamped to 99
on the server, followed by NotifyLoadingPercent 227 broadcast. It is unimplemented
here. Completion 487 is a later, separate request; it was not accepted or answered.
No retry or timeout caused a new server response within the bounded attempt.

Two distinct healthy connected samples prove client_step=4, game_status=3, period=5,
all ten heroes confirmed. UI evidence shows the ten hero VS loading screen. Later
client-owned loading continued after the planned socket close to visual WAITING=5
and a displayed 99%; these later samples are excluded from connected acceptance
proof. They do not establish a ready acknowledgment or gameplay start. There are
zero runtime tracebacks and no unexplained crash. See first_loading_request.json,
live_state_evidence.json and transport_verification.json.

## Attempts, tests, integrity and cleanup

lock-01 tested only authoritative human acknowledgment. loading-02 added the tested
AI and period progression and loading contract. Both succeeded without speculative
responses or a protocol correction loop. attempts.json records enabled responses,
timers, expected/actual outcomes and the stop conditions. Historical gateway exit
classification returned 1 for successful new boundaries; the CLI now recognizes
human_lock_accepted and first_loading_request_captured as success. The captured
run.json stop reason, rather than that old exit classification, proves the live
boundary. Final tests cover the updated implementation.

202 tests cover the 190 preserved historical cases plus exact 1406, invalid/stale
confirmation and cancellation, deterministic AI eligibility/lane/duplicate rules,
per-member timed updates, all-confirmed gating, full final preparation, END/225
ordering over real sockets, loading decoding/malformed traffic, capture-only
dispatch, cleanup, and temporary-only mutation. Independent hall/combat compression
streams and hall pongs are also verified from both live captures.

PostgreSQL was never reset. Account/player/profile/timestamps/migrations match.
No new human/AI accounts or persistent battle data exist. Device cleanup initially
stopped safely on a new loading-generated .dat path. That exact file was preserved
under private/after before removal. All original device files and hashes were then
restored; staged overrides and host generated files were removed. Client, gateways,
watchers and project PostgreSQL are stopped; development ports are verified free.
The original guest, database and emulator are retained.

Changed implementation: combat_gateway/hero_select.py, gateway.py, loading.py,
session.py, server.py, hero_lines.json, tests/test_loading_boundary.py; a two-name
success classification in dev_gateway/server.py; read-only combat_observe.py;
combat gateway README, HANDOFF.md, ROADMAP.md and this phase's evidence tools/docs.
Pre-existing workspace changes and prior artifacts remain intact.

## Evidence limits and Phase 7C-5

CONFIRMED live: authoritative human lock, nine valid AI selections/locks, all-member
completion, full final preparation, source-ordered 225/END, loading subsystem and
VS UI, first automatic 486/0, unanswered stop, healthy connections and DB integrity.
CONFIRMED source only: later 227 progress broadcast, 487 completion handling, expiry
fallback and map-init dependency. INFERRED: replacement allocation/session adapter
and chosen deterministic outcomes as a substitute for original randomness.
UNKNOWN: original production seed/scheduler, optional forged loadout parity, and
the complete later map/entity/synchronization contract. None blocks this boundary.

Phase 7C-5 starts at captured 486: audit and test its progress/227 contract, then
trace the online loading completion 487 and first required server map-initialization
dependency. Establish the exact 409 contract and ordering before any separately
authorized map-init attempt. No further 7C-4 live run is needed. See
phase7c5_readiness.md. Do not infer spawn or gameplay readiness from a 99% UI.
