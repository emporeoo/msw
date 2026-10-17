# Phase 7G-1 lifecycle and notification order

Evidence tier: CONFIRMED source/tests unless explicitly marked otherwise. Attempt 4
adds the one-client live evidence below. This is
client-derived reconstruction, not original dedicated-server or hall-service parity.

## Surrender

`setting_02.Panel.SurrenderOrExit` closes settings and uses the original confirmation
box (prompt 5999 before ten combat minutes). Its callback calls
`NotifyServer('NotifySuggestSurrender', main_unit.guid, faction)`. The GUID is an
integer, not a unit-reference extension. Wire opcode 511 has two arguments. The
vote control sends integer GUID, boolean decision, opcode 512.

`visual_notify` dispatches to `SurrenderSystem.OnSuggestSurrender`, then
`NormalSuggestSurrender` for match 6. MapInfo inheritance resolves
`pvp_5v5_match_pre_com` and rule `sync_5v5_basic_com`. The rule permits the original
give-up control. Match 6 inherits match 13 and does not enable fast surrender.
Core and visual environments read enable/CD from MapInfo, with const fallbacks:
420 seconds plus 8000 ms introduction = **428000 ms**; cooldown **120000 ms**.

The source snapshots online player GUIDs at suggestion. This reconstruction admits
only bound online human owners; computer actors never vote. The original external
`IsPlayerOffline` implementation is unrecovered, so its precise treatment of AI is
UNKNOWN. Human-only eligibility is the authorized project policy, not proof of that
external implementation. An offline peer is excluded before the snapshot. A peer
disconnecting during a vote does not change the frozen source electorate.

Thresholds: 5 voters need 4 yes; 4 need 3; 3 need 2; 2 need 2; 1 needs 1. Suggestion
is the proposer's yes vote. A suggestion during an open vote becomes a yes decision.
Duplicates do not count twice. Decisions have no vote ID or timestamp on the wire;
an old decision cannot be distinguished from a new one during a later open vote.
TCP/session ownership and the 120-second cooldown bound this limitation.

| Logical time | Action |
|---|---|
| suggestion | faction-scoped `NotifySomeoneSurrender(guid, True, eligible_count)`, 236 |
| subsequent accepted decision | faction-scoped `NotifySomeoneSurrender(guid, yes, 0)`, 236 |
| all decided, or 15000 ms timeout | evaluate threshold, on the source 1000 ms polling cadence |
| failed vote | faction-scoped `NotifyTeamSurrender(faction, False)`, 237; reset decisions, retain cooldown |
| successful resolution +1000 ms | all peers: `NotifyTeamSurrender(faction, True)`, 237 |
| team notification +5000 ms | all peers: `NotifyGameOver(5, None, base_ref, [faction], info)`, 230 |
| immediately after notification | `ServerGameOver`: authoritative flag, OVER 5, shutdown deadline +3000 ms |
| deadline | one `CombatGameShutdown`, drain required end journal, release old runtime |

The one-voter path resolves immediately. For two voters, a second vote before the
next polling boundary resolves at that boundary, then waits another second before
237. Source timeout/reset and success notification order are pinned and tested.

## Timing ownership and teardown

Normal gameplay retains the prior session-driven bounded 15 Hz loop. Match-end
deadlines and the end journal belong to one `MatchEnd` shared by paired peers. A
minimal pending shutdown clock survives socket/session close and remains polled by
the gateway. This is the only timing ownership pulled forward from 7G-2. It does not
add economy, a full simulation scheduler, or source phase handlers.

OVER freezes total gameplay time and stops movement, lifecycle, attack, damage,
death drain and sync advancement. The current clock continues for shutdown.
Already queued journals can drain. Direct-damage semantics are not redefined.

INFERRED development timing policy: a large delta services successive logical
deadlines in order rather than adding five seconds to a delayed coroutine wake.
Equal/lagging paired polls are inert. Simultaneous faction timers choose faction
order; original external scheduler tie order and wake frequency remain UNKNOWN.

Static result metadata is copied at match start; its builder retains the shared
combat state rather than the first session or its destructible startup/world.
Paired update exclusion makes an update and its OVER decision atomic against peer
updates. This remains the existing session-driven loop, not a new scheduler.

Paired hall callbacks and shutdown tasks are posted to each owning connection's
inbox. Socket sends happen outside match/combat locks. Both peers release their
sessions before the shared coordinator clears combat, lifecycle, queues, roster,
loading/confirmation sets and clocks. Retired disconnected gateways also finish
teardown and return as reusable listeners. A peer whose hall loop has exited
(review R1) receives no callbacks: `PairedMatch.post` refuses its dead inbox, the
teardown barrier waits only on live owner threads, `disconnect_hall` re-checks a
pending barrier, and the departed gateway is dropped at the single release. A new allocation receives new runtime objects
and an independent GUID allocator. Captured diagnostics and the hall's single frozen
result copy are not combat routing state.

## Results and return: correction to the proposed path

`NotifyGameOver` enters IN_BILLING 3, stores `game_over_args`, and directly invokes
`combat_visual.ProcessGameOver`. The visual coroutine plays the end presentation,
releases visual state and passes the received `GameOverInfo` to the original award
and overview panels. Normal results do **not** wait for `GetCombatGameOverInfo`.

The hall callback `CombatServiceCombatGameOver(map_guid)` clears player combat
data. `GetCombatGameOverInfo(map_guid, cb_id)` / `GetCombatInfoResult(combat_info,
cb_id)` is a separate recover/detail path. `player_reconnect_combat_logic` sets
`need_show_game_over_ui` after reconnect fails with `is_game_over=True`;
`player_hall_logic.ActionStep_GameOverUi` then issues the query. Reconnect is outside
7G-1. The handler and callback echo are server-tested; this does not prove that the
normal live surrender flow sends this query.

`game_over_ui_new.BackToHall` calls `visual_main.CombatGameOver`, then
`LeaveGameOverUI` returns to the hall and sends `LeaveCombatGame(is_play_again)`.
The hall releases its old allocation only after both shutdown and that request.
Repeated leave cannot release a newer allocation. Results stay transient; no SQL
settlement, progression or history is introduced.

The payload uses actual gold, damage, soldier kills, hero identity/level, summoner
spells and win/faction state. Other combat counters describe absent local events.
The source no-hero-kill/assist/resource case reaches score's 2.2 floor and elects no
MVP. Rank/MMR, settlement and progression fields are omitted. Client UI rendering
and live reader compatibility are CONFIRMED for the bounded idle match in attempt 4.

## Live confirmation and limits

One original UI suggestion at server tick 478200 produces 236, then 237 at 479200,
230/OVER at 484200 and shutdown at 487200. Wire 236-to-237 is 984.524 ms;
237-to-230 is 5004.139 ms; OVER-report-to-shutdown is 2992.520 ms. Logical deadlines
match exactly, with wall variation within the existing 15 Hz frame period.
Reason is SURRENDER 5, failed faction 1/base 27, one game over and one shutdown.
Client receive ticks are 478136, 479170 and 484169. The client closed combat TCP
48.641 ms after the OVER report; no combat output was sent in that connected window.
The only post-OVER input was a non-gameplay opcode 1800 voice-state notify, recorded
OVER/applied=False. Rejection of movement/attack input after OVER is source/test
tier. Shutdown completed through the socket-closed pending timer. No periodic full
state comparison was captured. Freeze guards remain source/test evidence.

Both original results panels rendered directly from 230, with no natural recovery
query. Original Leave returned to the hall group/queue UI and released the old
allocation; normal re-queue created fresh generation 2 in the same process. The
paired two-voter and recovery paths remain source/test-only.

The original award panel's percentile uses MVPFakeProto/random fallback, and its
Coin Collector label follows `game_over_award_new.SetBattleAch` contribution ranking. These cosmetic displays are
not authoritative ranking, progression or settlement. See REPORT.md.
