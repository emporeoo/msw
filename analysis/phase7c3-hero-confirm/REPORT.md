# Phase 7C-3: selection period, accepted hero and confirmation capture complete

Two live combat attempts completed the requested boundary using the retained
aid2/role_guid2/region4 player and original HallUI -> Match -> PvE Clash -> Easy ->
Match -> Accept controls. The agent operated the visible emulator UI. Captain
America1001 was accepted in temporary server state and the real client. The
original Lock Hero button emitted a genuine1453 request, captured and understood
without acknowledgment. No loading started. No1406,225,409,228, battlefield entry,
entity spawning or combat synchronization was implemented.

190/190 tests pass, including all169 historical tests with their15 source files
unchanged. Database account/player/profile/timestamps/migrations are identical
before and after. Cleanup restores113 original document hashes and original
package/config hashes; client, gateways, watchers and project PostgreSQL are
stopped, all five development port checks pass, guest/database retained.
The existing secret audit found zero matches across704 publishable files. It
checked project/database credentials, SDK raw values, device UDID forms and the
combat session label. Details are in [secret_audit.json](secret_audit.json).

## Source reconstruction and state ordering

31 active modules were selected against a fresh installed script.npk copy and the
base archive. Blob/source hashes and actual virtual paths are recorded in
[source_evidence.json](source_evidence.json). Recovered Python was inspected as
data, never executed as game code on the host. Existing matched ARM64 protobuf
descriptors suffice. No native reverse engineering, binary patch or unresolved
native transformation was needed.

CONFIRMED source sequence:

1. StartHeroSelect sets server game statusSELECTHERO2, initializes pools/periods,
   sends1400 with initial periodNONE0, then entersWAITING1.
2. BaseWaiting has0ms. The next period update entersSELECT_HERO3.
3. BaseSelectHero.EnterPeriod calls PlayerStartSelectHero on all10 members:
   hero0, member statusSELECT1, active set containing all10 GUIDs. Then1402 is sent.
4. Original hero tile sends1452. PlayerSelectHero validates period/membership/
   status/availability and duplicate rules, stores the hero, then NotifyAll1405.
5. The separate Lock Hero button sends1453 with is_confirm=True. Original true
   confirmation setsCONFIRM2 and emits NotifyConfirmSelectHero1406. This response
   remains unimplemented and was not sent.
6. All active members confirmed, or45s expiry, finishes the selection period.
   Source auto-selects/confirms remaining members on expiry. FINAL_PREPARE4 is20s
   foraitrain; END5 invokes combat_system.StartLoading, leading to225.
   These continuations remain source findings only.

The decompiler misleadingly placed the cancellation SELECT assignment after the
true-confirm branch. Normalized Python2 bytecode resolves it: the human true
branch jumps from236 to320, bypassing the cancellation block261..317. See
[bytecode_audit.json](bytecode_audit.json). No reasoning/native escalation needed.

## Exact new contracts

Both server notifications use IGateClient.notify_message gate8, protobuf
NotifyMessage required field1 bytes. MessagePack opcode is the final list item.
All named keys and ordinary Python2 strings useBIN, numbers useINT.

```text
NotifyUpdatePeriod1402:
  [1, {BIN left_duration:0}, 1402]
  [3, {BIN left_duration:45000,
       BIN active_player_list:[10 BIN roster GUIDs]}, 1402]

NotifySelectHero1405:
  [EXT47(human_guid),
   {BIN select_hero:1001, BIN select_status:1, BIN hero_info:{}}, 1405]
```

1402 is one-way. left_duration is relative milliseconds, not an epoch or absolute
deadline; the client adds it to visual_env.total_tick_time. The server uses a
monotonic local45s deadline. WAITING carries no active-player list. SELECT_HERO
carries all10 members, including AI. It carries no roster record or explicit
per-member status, skin, faction or slot.

The normal1402 receiver changes selection period, active list and timer, then
starts the original countdown. It does not mutate client CombatMember.status.
Thus before1405 the correct server status isSELECT1 while the client replica
still hasNONE0. An extra client-state mutation or speculative member notification
would contradict the inspected receiver. After1405 both human replicas have1.

1405 is one member update, not a whole selection model. ProtoEncoder calls
bson_msgpack.msgpackext: CombatMember becomes MessagePack extension47 containing
the member GUID bytes. ext_hook resolves it to the existing CombatMember before
NotifySelectHero.UnpackSelectHeroInfo and the UI run. A plainBIN GUID is not an
equivalent encoding. Empty hero_info is the minimal GetHeroSelectInfo(NONE) result
for this player's empty profile. Default cosmetics/loadout are read locally.
No extra timer, auto-confirm, lock, faction or slot fields are present.

## Validation, mutation and genuine client acceptance

At2026-10-15T05:44:42.609509Z the Captain America tile emitted gate7
IGateSvr.notify_message, NotifyPlayerSelectHero1452:

```text
[BIN '4d53574c4f47494e30303031', INT1001, BOOLfalse, INT1452]
```

The dedicated selection module validates the exact owning combat session,
current hall allocation/player/map, allocated human GUID, roster object
membership, MAN1 type, retained role_guid, active list,SELECT_HERO3, memberSELECT1,
unexpired deadline, integer hero in both public pool91 and human availability87,
ban exclusion, and same-faction duplicates. Opposite-faction duplicates are
allowed byaitrain. A repeated identical pick produces no mutation or response,
matching PlayerSelectHero's no-op. Re-picks remainSELECT. Malformed wrappers,
wrong argument types/counts, stale/copied sessions, wrong GUID/player, AI members,
unavailable/pay-only/banned heroes, invalid status and expired requests fail.
auto_confirm=True is explicitly rejected without mutation at this bounded stage.

Only the temporary member record changes: integer key7=1001, key6 remains1,
key12={}. The temporary selection state becomesSELECTED. No player profile,
ownership, SQL row, migration, account or progression is changed. Disconnect
clears member/active references, owner and deadline, and drops bootstrap/selection.

The server sent1405 at05:44:42.610328Z. The real client displayed Captain America's
3D model, selected tile, team portrait and Lock Hero button. Read-only observer
state independently records ui_selected_hero1001, ui_display_hero1001,
ui_has_selected=True and human CombatMember hero1001/status1, period3/client_step3,
ten members/nine AI.49 distinct accepted sample ticks span25.277s while both
gates are connected. Duplicate observer subscriptions mean this is not49 seconds
of independent observations. Stale samples after disconnect are excluded.
The full final runtime log contains zero tracebacks. See
[live_state_evidence.json](live_state_evidence.json).

Both combat directions independently inflate to the captured frames. The final
attempt has8 inbound/7 outbound combat frames; period-only has6/6. The separate
hall outbound stream also validates29 frames, with five HallPing responses during
selection and the planned capture tail. No mixed compression stream is used.
See [transport_verification.json](transport_verification.json).

## Confirmation capture and stop

At05:44:58.257165Z the original Lock Hero button emitted gate7
NotifyPlayerConfirmSelectHero1453:

```text
[BIN '4d53574c4f47494e30303031', INT1001, BOOLtrue, INT1453]
```

It carries GUID, selected hero ID and is_confirm, with no skin, service route,
callback ID or entity RPC hash. This was an explicit original UI action, not an
automatic timer event or fabricated/replayed packet. The client optimistically
shows Unlock/skin UI, but runtime member status remainsSELECT1 because1406 was
withheld. That visual change is not proof of an authoritative lock.

The gateway verifies the request matches the accepted human pick, records it and
freezes application dispatch. It leaves the request unanswered, retains a10s
observation tail, closes combat and retains the established12s hall cleanup tail.
On selection expiry without a captured request, the experiment disconnects and
does not auto-confirm or enter another period. Exact stop: accepted1001 plus
first real confirmation request, before1406,FINAL_PREPARE/END and225.
See [confirm_request.json](confirm_request.json) and
[message_order.json](message_order.json).

## AI, evidence limits and next milestone

CONFIRMED source: AI pick from benefitaihero intersected with the public pool,
using remaining lane coverage and core randomness. Ordinary PvE selection is
scheduled after enteringSELECT_HERO, initially2..5s, with later re-pick and
confirmation timers. AI are not assigned synchronously by1402, human1452,1405
or human confirmation. No AI pick is required to emit the human Lock request.
This milestone therefore defers AI selection entirely. Server AI status1/hero0
and client AI status0/hero0 reflect no member updates sent for them. AI remain
temporary CombatMembers with no PlayerAvatar, SQL account, credential or ownership.

CONFIRMED live:1402 contract and countdown/active list,1452 acceptance,EXT47/1405
application, UI plus runtime1001, genuine1453 and no loading. CONFIRMED source
only:1406 lock semantics, later AI scheduling,FINAL_PREPARE20s and END/loading
edge. INFERRED: bounded replacement session adapter and applying the previously
audited core fill policy to the hall allocation. UNKNOWN: proprietary production
queue/service scheduling, random seed parity and full loading state contract.
None blocks the completed boundary. See [unresolved.md](unresolved.md).

Exact Phase7C-4 starting task: acknowledge the captured1453 through source-backed
1406, implement only required deterministic/testable temporary AI picks and locks,
then audit selection completion and225 before the first bounded loading attempt.
Map initialization, spawning and synchronization require later scope. See
[phase7c4_readiness.md](phase7c4_readiness.md).

Implementation changes: hero_select.py, gateway.py, session.py, server.py,
read-only combat_observe.py, new test_selection_accept.py, gateway README,
HANDOFF.md andROADMAP.md. All pre-existing workspace changes are retained.
Artifact and file inventory: [changed_files.json](changed_files.json).
Four checkpoints are undercheckpoints; per-attempt changes/results are in
[attempts.json](attempts.json). Raw device logs, screenshots and captures remain
under ignoredprivate paths. Integrity evidence: before-db.json, after-db.json,
tests.json, cleanup.json andsecret_audit.json.
