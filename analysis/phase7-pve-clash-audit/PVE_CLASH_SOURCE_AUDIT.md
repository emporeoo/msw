# PvE Clash source audit

2026-10-21. Opus research only. No production code, accepted test, golden, pin, source
pin, master scope, database, device or Git state was changed. Recovered client Python was
read as text and parsed as literals (restricted AST reader); nothing recovered was imported
or executed. Cited sources and inspected production files are hash-pinned in
[`source_hashes.json`](source_hashes.json); the entry state is in
[`research-entry.json`](research-entry.json).

Labels: **CONFIRMED** = read directly in recovered client Python/data or accepted project
evidence. It is not dedicated-server parity. **INFERRED** = reasoned conclusion.
**UNKNOWN** = unresolved, usually because the deciding logic lived in unrecovered NetEase
hall/matchmaking services.

The proposed scope corrections that follow from this audit are in
[`PHASE7_SCOPE_ADDENDUM_PROPOSED.md`](PHASE7_SCOPE_ADDENDUM_PROPOSED.md).

## 0. Baseline

| Item | Value |
|---|---|
| HEAD | `2133472` "Complete 7J-1" on `main`; tracked tree clean, index empty |
| 7J-1 | **Committed by the owner at `2133472`**, including Opus's review fixes and `golden_wave_v2.json`. All 113 files pinned by `implementation_pins_v8.json` match HEAD byte-for-byte. |
| Stale docs | HANDOFF.md and ROADMAP.md still say 7J-1 is uncommitted (HEAD was `7810efd` when they were written). Not edited here; this assignment is limited to new analysis documents. |
| Master scope | `analysis/phase7-master-scope/SCOPING.md`, unchanged |

## 1. Answer

**The owner's hypothesis is supported by the client's own data, with one qualification.**

- PvE Clash is designed as **five human players on faction 1, matched together, against
  five computer-controlled heroes on faction 2**. The match table's own remark says so
  ("5玩家匹配打人机", *five players matched to fight computers*). The queue
  configuration, the party size and the match-confirm UI are all consistent with it
  (CONFIRMED, §2).
- "PvE Easy" is **not a separate mode**. It is the *Easy* difficulty of PvE Clash. Our
  current target, match 6 on `pvp_5v5_match_pre_com`, **is authentic PvE Clash (Easy)**
  (CONFIRMED, §2.1).
- The qualification: the shared game core fills **every** vacant slot, on both factions,
  with an AI member when the map rule says `is_ai_fill` (True here). A match that starts with
  fewer than five humans therefore runs correctly with AI allies (CONFIRMED core code, §3).
  Whether NetEase's live matchmaker ever *started* a PvE Clash queue with fewer than five
  humans is **UNKNOWN**. That decision belonged to the unrecovered hall/match service.

Classification against the four options in the brief:

| Option | Verdict |
|---|---|
| 1. Intentional, valid development subset of real PvE Clash | **Yes, for the runtime.** One or two humans plus AI fill is a configuration the authentic core supports. It is a subset of the five-human design, not the design itself. |
| 2. A separate PvE Easy / VS Computer mode | **No.** Easy/Normal/Hard are three difficulties of one menu mode. The source's separate "one human + four AI allies vs five AI" modes exist (1v9, §2.3), but they are hidden "Match Game" variants, not PvE Clash. |
| 3. An incorrect assumption | **Partly, in wording.** The master scope (§3, §27) states the mode as "vs computer, with one or two allied humans" and as CONFIRMED "ten heroes, nine idle computer heroes". That describes our solo development roster, not the authentic mode, whose full composition has **zero** allied computer heroes and **five** enemy ones. |
| 4. Unresolved for lack of server behaviour | **Partly.** Queue start conditions with fewer than five humans, AI-fill timing in the live queue and the semantics of `faction_ai_count`/`match_ai_timeout` for this match type are UNKNOWN. |

## 2. Mode identity and configuration

### 2.1 Menu, mode and match identifiers (CONFIRMED)

`game_data/MatchUIProto.py` (`a6048cb6`:19-27) and its English table
(`game_data_langs/en/MatchUIProto.py`, `39f280e1`):

| UI id | Chinese | English UI | match_id | Internal enum (`both/consts.py` `EMatchId`) |
|---|---|---|---|---|
| 120 | 人机对战 (menu) | **PvE Clash** | — (`sub_ids` 121, 122, 123) | — |
| 121 | 简单 / 人机匹配-简单 | Easy / "PvE Match - Easy" | **6** | `COM5V0` |
| 122 | 普通 / 人机匹配-普通 | Normal / "PvE Match - Normal" | 13 | `COM5V0_HARD` |
| 123 | 困难 / 人机匹配-困难 | Hard / "PvE Match - Hard" | 15 | `COM5V0_HELL` |
| 320 | 英雄特训 | Hero Training | 301 (`TRIAL`, local, type 100) | separate local mode (Phase 6C) |
| 330 | 新手训练 | Novice training | newbie maps 201–216 | separate tutorial modes |

The English match name for 6, 13 and 15 is "PvE Clash" in every case
(`game_data_langs/en/MatchIdProto.py`, `660df773`). Internal names lag the UI by one step:
the UI's "Normal" is enum `COM5V0_HARD` and the UI's "Hard" is `COM5V0_HELL` (remark 炼狱).
This matters only for naming.

### 2.2 Match rows (CONFIRMED)

`game_data/MatchIdProto.py` (`054d4d1a`:51-71) and `game_data/MatchProto.py` (`9f0ba8b7`:445):

| Field | match 6 | 13 | 15 |
|---|---|---|---|
| remark | **5玩家匹配打人机** (five players matched to fight computers) | …（困难） | …（炼狱） |
| map_name | `pvp_5v5_match_pre_com` | same | same |
| group_id | `match_5v5` | same | same |
| hero_select_type | `aitrain` | same | same |
| match_class | (`pve`, `match`) | same | same |
| match_type | **3** | 3 | 3 |
| settlement_id | 2 | 2 | 2 |

MatchProto type 3 (the queue definition): `faction_count 2`, **`faction_player_count (5, 0)`**,
`faction_ai_count (0, 0)`, `match_ai_timeout 0`, `need_match True`, `need_confirm True`,
`accept_distance 20.0`, `finder_level True`. For comparison, type 1 (Match Game, PvP) has
`faction_player_count (5, 5)`.

`game_data/GroupProto.py` (`6a144e68`:9): `match_5v5` is `faction_count 1`, `faction_size 5`,
not a room. A PvE Clash party can therefore hold **up to five humans**.

Map rule `sync_5v5_basic_com` (`game_data/MapRuleProto.py`, `d1454dd4`:63, inheritance
resolved): `faction_slot_num (5, 5)`, **`is_ai_fill True`**, `is_show_fog False`.

Hero selection `aitrain` (`game_data/MapHeroSelectProto.py`, `caec1538`:38, inheriting `test`
and `default`): `factions 1`, `hero_limit 5`, `can_du_1_faction False` (no duplicate hero within
a faction), `can_du_2_faction True`, `com_hero_list 'benefitaihero'`, `prepare_time 20`.

AI grade (`game_data/AIMapProto.py`, `d15e0a73`:19-40): match 6 → `ai_id '1018'`
("AI分级-AI普通图"), 13 → `'1019'`, 15 → `'AIMapUBProto'` (utility AI). All three use
`tuoguan_ai_id '1025'`, the takeover AI for a human who disconnects or idles.

### 2.3 The separate one-human modes (CONFIRMED)

The source does model "one human with AI allies" explicitly, but in other modes:

| match | Type | `faction_player_count` | `faction_ai_count` | Remark | UI |
|---|---|---|---|---|---|
| 9 / 10 | 6 / 10 | (5, 0) | (0, 5) | 福利匹配/排位 (welfare match/rank) | shown as "Match Game"/"Ranked Game" |
| 11 / 12 | 7 | **(1, 0)** | **(4, 5)** | **1v9匹配/排位** | shown as "Match Game"/"Ranked Game" |
| 33 / 34 | 7 | (1, 0) | (4, 5) | 1v9萌新AI (novice AI) | same |
| 136 | 200 | (0, 0) | (5, 5) | 团战测试 (all-AI test) | not exposed |

So the composition our development roster uses (one human, four AI allies, five AI enemies)
is the source's **1v9** composition. Those are hidden bot matches presented under the normal
Match Game label, all on the same `pvp_5v5_match_pre_com` map. They are not PvE Clash.

### 2.4 Hall and confirmation UI (CONFIRMED)

- `hall_scene.CreateGameByMode` calls `RequestMatch` directly only when
  `faction_count × faction_size ≤ 1`. PvE Clash (1 × 5) always creates a server team first
  (Phase 7A `online_paths.md`, live-confirmed).
- `match_confirm.SetInfoToEnptyTeam` (`c1e400a8`:163-172) draws **five computer heads** for an
  empty second team, and only for `COM5V0`, `COM5V0_HARD` and `COM5V0_HELL`. The panel has ten
  head slots, five per team (`c1e400a8`:56-64, 118-160). The first team shows the matched
  players from the server's `confirm_info`. Players flagged `is_robot` auto-confirm after a
  server-supplied `confirm_delay` (`c1e400a8`:195-228).
- Phase 7A served `confirm_info [[self], []]` with one human and the client accepted it. That
  proves client tolerance, not original queue behaviour.

## 3. Combat-side composition and control (CONFIRMED core code)

The game core (`gcore`) runs under `switches.IS_SERVER` on the dedicated server and locally for
offline maps. The following is shared core code. Its execution on the original dedicated
server is INFERRED from the `IS_SERVER` branches; the dedicated server itself is unavailable.

1. **AI fill.** `CombatGame._InitCombatGame_Template` (`gcore/entities/combat_game.py`,
   `03257f9c`:696-779) reads `faction_slot_num` and `is_ai_fill` from the map rule. For each
   faction it appends the supplied `faction_players`, then fills every remaining slot with
   `{'is_fill_robot': True, 'guid': 'ai_fill_' + id, 'name': '', 'is_robot': True, 'icon': 41}`
   (line 750). A supplied (non-fill) AI member is marked `fake = True` (line 768).
   The fill is faction-agnostic: vacant faction-1 slots get AI exactly as faction 2 does.
2. **Control identity.** Each hero is created per room position from a `CombatMember`. Its actor
   carries `is_computer` (`unit_system.CreateHeroForPlayer`, `6832c884`:1677-1715). Every AI
   path checks `hero.actor.is_computer`, never a faction or position (`ai_system`, `1c5f43ae`:
   282-305, 345-372, 1313-1334).
3. **Hero selection.** AI members (`EMemberType.AI`) pick through `AISelectHeroLikeMan`, which
   runs alongside human selection; their pool is `benefitaihero` intersected with the open pool
   (`base_select_hero`, `1aab47e0`:56-75, 105-119, 242ff).
4. **Mixed-team behaviour.** `ai_system.GetAiFaction` counts computer heroes on both factions to
   find the "more-AI" and "less-AI" factions (`1c5f43ae`:345-372). `_NeedCheckWayChange`
   (426-447) adjusts lanes when exactly one human plays with more than one AI. The hang-up logic
   (1540-1570) counts *human* heroes on the less-AI faction whose `take_over_status` is set,
   that is, humans under takeover AI.
5. **Lanes for AI.** `aitrain` makes AI heroes use their default hero line
   (`SetAIDefaultRolePos`, 1966-1993; `CreateHeroForPlayer`, 1685-1690).

So the core supports any mix from 0 to 5 humans per faction. For PvE Clash the authentic
default is five humans on faction 1 and five AI on faction 2, with AI filling any faction-1
vacancy and taking over a disconnected human.

## 4. What remains UNKNOWN

| ID | Question | Why unknown | Consequence |
|---|---|---|---|
| A-U1 | Did the live queue start a PvE Clash match with fewer than five humans (and so with AI allies)? | Matchmaking ran in the unrecovered hall/match service. The client only receives the result. | A 1–4-human match is a **supported** configuration, but not a proven historical queue outcome. Label it a development configuration. |
| A-U2 | Meaning of `faction_ai_count (0, 0)` and `match_ai_timeout 0` for type 3 | Only the server matcher reads them; there is no client reader. Type 104 uses timeout 10 with AI (0, 5). | Do not read them as "no AI ever". The enemy computer heroes come from map-rule fill, not from these fields. |
| A-U3 | Whether the queue added disguised robot players (`is_robot`) to faction 1 | `confirm_info` was server-supplied. | None for Phase 7. |
| A-U4 | Exact takeover (1025) trigger and timing for an idle or disconnected human | Partially in core, partially server policy | Belongs to 7N robustness, not 7J/7M. |
| A-U5 | Behaviour difference between AI grades 1018, 1019 and UB | Large hero-AI trees; out of scope | 7M implements a bounded subset for one grade (Easy). |
| A-U6 | Settlement differences (`settlement_id 2`) | Hall-side, unrecovered | Phase 8. |

## 5. Architectural reuse audit (current implementation, read only)

Classification key: **R** reusable as implemented; **B** reusable with bounded adaptation;
**C** requires architectural correction; **N** not yet implemented or established.

| System | Evidence (current code) | Class | Notes |
|---|---|---|---|
| Party / team creation | `server/dev_gateway/room.py`: `Teams.create` refuses any `invite_list` ("invitations require other humans"); one member per team | **N** | No party invites, no shared team across halls |
| Matchmaking / queue | One allocation per hall connection; the two-human path is the development `PairedMatch` | **N** | No queue that gathers N humans |
| Match container for several humans | `paired_match.PairedMatch.entity_ids = (b'MSWLOGIN0001', b'MSWLOGIN0002')`; `match_requested` requires exactly two distinct accounts; `selection_time` requires `len(self.gateways) == 2`; `paired_server.py` hard-codes two devices and ports `22104+10i` | **C** | The shared-state *mechanisms* (one `CombatDamage`, one `MatchRuntime`, roster copy, shutdown barrier) generalize. The container is pair-shaped and must become an N-member match. Bounded, but a real redesign of this module. |
| Roster and AI fill | `roster.validate_roster`: `1 <= len(humans) <= 2`; humans must occupy positions `1..len(humans)`; `faction == (1 if position <= 5 else 2)`; AI fields restricted to the source fill shape | **B** | Widening to 1–5 faction-1 humans is a small change; the fill already follows the source rule. Humans on faction 2 (PvP) need more (positions 6–10 as humans). |
| Battle bootstrap | `battle_bootstrap.BattleBootstrap.create`: `allocation.match_id != 6`, `team.mode_id != 121`, `len(team.members) != 1`, fixed `MAP_NAME` | **B** | Mode constants are embedded in a shared component. Parameterize by match proto (6/13/15) when other difficulties or modes are added. |
| Session ↔ human ownership | `session.expected_humans`, `allocation.humans` (lists); `actors.create_actors` checks each human's position and `role_guid`; `pregame.main_unit_guid` requires exactly one owned human per session | **R** | One session owns exactly one main unit. This is the right per-connection invariant for N humans. |
| Hero selection | `hero_select.py` checks `match_id == 6` and the allocated humans list; AI picks are scheduled | **B** | With several humans, `can_du_1_faction False` makes the carried **F4** (simultaneous duplicate pick) a real correctness gate. |
| Heroes limited to faction 1 for humans | Roster validation only; `static_world`, `fountain`, collision grids, `match_end` and `wave_sight` all key on the actor's faction | **B** | Only the roster/bootstrap rules force humans onto faction 1. The gameplay engines are faction-generic. |
| AI on fixed factions/slots | AI kind comes from member type 2 and `is_computer`; no engine assumes AI is faction 2 | **R** | Matches the source's controller-by-actor model. |
| Per-client vs match-owned simulation | `MatchRuntime` is the only clock; one lane per bound human unit; sessions only drive and drain (`gameplay_start.update`) | **R** | The intended "one authoritative simulation" exists. |
| Player input authority | `attack_input.receive(frame, movement, combat)` and `BasicAttacks.bind_owner` reject a movement owner whose actor differs (`basic_attack.py`:102-118); dead heroes refuse movement | **R** | Per-session ownership is enforced. |
| Shared combat state and concurrent commands | One `CombatDamage` per match; its `RLock` doubles as the runtime lock; `attacks.owners` is a dict of human owners | **R** | Ready for several human owners. |
| Computer-hero control | Computer heroes exist and can be targeted, killed and rewarded, but have no controller. `combat_damage.py`:386 and 429 allow attacks only by human heroes; `Movement.create` refuses a computer actor | **N** | 7M. A controller seam (human input or AI brain → the same attack/movement intents) is the recommended shape. |
| Journal routing and fan-out | `ALL` / `FACTION` / `RECIPIENT` scopes with one cursor per session (`match_runtime.drain`) | **R** | Generalizes to N recipients. |
| Peer human position replication | The runtime journals each human's `NotifyPosToAllList` as `RECIPIENT(own unit)`. Peers receive it only through `PairedMatch.sent`/`flush`, a pair-specific relay with a fixed `replicated` name set and a 256-frame failure cap | **C** | With N humans this must move into the match journal (`ALL`/visibility-scoped), with the relay retired. |
| Journal growth | `runtime.journal`, `combat.events` (+ `event_factions`, `event_recipients`), `combat.deaths`, `results` lists grow for the whole match; cleared only at close | **B** | Already a 7J-2 concern (long matches). Multiplies with fan-out. |
| Socket send isolation and slow clients | Sends happen on each gateway's owner thread outside the simulation lock; `send_local` uses a 2 s `sendall` timeout; one gateway per human connection | **B** | A slow client stalls only its own thread. WAN backpressure (F2) remains carried; the paired backlog cap is pair-specific. |
| Disconnect | `PairedMatch.disconnect_gateway` unregisters the lane, marks the voter offline and detaches attacks; the hero stays idle. DEATH-4 remains development policy | **B** | The source replaces a lost human with takeover AI (`tuoguan_ai_id 1025`). N1 stays carried. |
| Game over, hall return, re-queue | `match_end.MatchEnd` supports 1–5 voters with source thresholds (`match_end.py`:206-230); paired shutdown barrier waits on all gateways; teardown is total | **B** | The barrier and per-hall results generalize; two-client live end is still unproven (7G-1 R1 note). |
| Concurrent matches | Each match owns its combat, runtime, GUIDs and wave state; 7J-1 two-match isolation test (integration) | **R** | Process-scoped development obstacle registry still must not be used by authentic objects (D1–D3). |
| Classic PvP map | Only `pvp_5v5_match_pre_com` assets exist | **N** | Match Game (match 1) uses map **`5v5_small`**; ranked uses `pvp_5v5_match_pre` / `pvp_5v5_match` (fog). PvP is a different map, not just a different roster. |

Two items are genuine architecture corrections (the pair-shaped match container and the
pair-only peer replication). Both sit outside the shared gameplay engines. The engines
themselves (runtime, journal, combat, towers, waves, economy, match end) are already
match-owned and faction-generic. Nothing found here justifies discarding them.

## 6. What this means for Phase 7

Detail and proposed wording are in the addendum. In short:

| Item | Original-client/source-supported | Current development/test configuration | Proposed project requirement |
|---|---|---|---|
| Mode | PvE Clash, match 6/13/15, map `pvp_5v5_match_pre_com`; five humans F1 vs five AI F2 | match 6 only; one human (or two in the paired harness) plus nine AI members | PvE Clash Easy (match 6), 1–5 humans on F1, AI fill per `is_ai_fill` |
| 7M AI heroes | Every hero whose actor `is_computer`: always the five F2 heroes; any F1 vacancy; takeover of a lost human | Nine idle computer heroes | Bounded D-1 behaviour for all computer heroes, with the five **enemy** heroes as the acceptance target. Ally fill uses the same controller. |
| 7N gate | Five clients in one match is the design | Two clients proven in 7C-9; two-client match end unproven | N-human generalization, then a five-human live acceptance gate (device and credential provisioning permitting) |
| P7-COMPLETE | — | "one or two allied humans" | Authentic composition stated; the one/two-human gate relabelled as a development tier |
| Phase 8 | Classic PvP on `5v5_small`, humans on both factions, matchmaking, rank | none | Preserve the controller-by-actor model, faction-generic engines and N-recipient journal |

None of this changes 7J-2, which is faction-symmetric and human-count-independent.

## 7. Sources

All cited files and the inspected production modules are pinned with SHA-256 in
[`source_hashes.json`](source_hashes.json). The active runtime copies of `both/consts.py` and
`both/consts2.py` (updater entries `d52f40e4`, `cf552240`) were checked: `EMatchId`,
`EMemberType`, `EUnitSubtype` and `EUnitMaxLevel` values used here are identical to the base
copies. No other cited file is replaced by the installed updater.
