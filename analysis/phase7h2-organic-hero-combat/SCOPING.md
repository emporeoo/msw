# Phase 7H-2: organic hero combat

Primary scoper/implementer: Codex. Frozen before production or accepted-test edits.
Baseline: `c0979de702c851aaf5191ad02fd1af5d0c69b30e`, `main`, initially clean.
The accompanying `scope_freeze.json` pins this document and the baseline inventory.
Amendments must be separate addenda. No commit, staging or push is authorized.

## Objective and acceptance

This restores the organic hero-combat deliverables deferred by the approved 7H-1
addendum. It follows master-scope hero lifecycle and shared attack ownership. It
does not depend on tower combat or bot navigation.

1. An owned Captain America 1001/current atk1 100101 accepts the original client's
   two-item 489 command targeting a genuine registered opposing hero. Identity,
   faction, life, space, selection and authoritative attributes are checked at
   acceptance and again as appropriate at hit. A stale/foreign reference cannot hit.
2. Existing attack animation crossings, cooldown, repeats, 297 and rocker behavior
   remain. Hero start range uses recent position snapshots and the current-distance
   tolerance from `cmd_system`; hit range is independently checked. A bounded chase
   uses the existing human movement lane and collision mapper. Stop/death/disconnect
   cancel chase, with no extra scheduler or general navigation/AI.
3. The secondary 25-unit/180-degree fan hits additional eligible enemies in distance
   order with NORMAL_RANGE provenance. Each gets its own HP, armor calculation,
   attribution and once-only death settlement. Buildings are excluded. The blanket
   enemy-hero isolation restriction is removed. Soldier primary behavior is retained.
4. Repeated kills select bounty from the victim's pre-death counters; first blood
   pays once. Combo windows, streak announcements, shutdown and faction counters
   follow the recovered source, including `phase_500_2` combat-status expiration.
5. Recent damage assistants and proximity reward recipients are distinct. A damage
   assistant remains eligible at distance/dead within the inclusive 10000 ms window.
   Same-faction-to-victim, killer, stale and expired history entries are excluded.
   Nearby same-faction heroes at center distance <=103 share rewards but receive no
   damage-assist KDA solely from proximity. Source integer shares and EXP weighting,
   recipient level differences, notifications and level-up interactions are tested.
6. Human death stops authoritative movement/casts/queued commands. Dead input cannot
   move or attack. Reborn synchronizes the existing lane and collision mapper with
   the faction well and clears obsolete attack intent. Fresh input can attack again.
7. The full phase-owned regression runner includes real PostgreSQL tests, no silent
   exclusions, sole expected failure N1, and independently reasoned numeric/golden
   checks. Historical accepted evidence remains byte-identical. Exactly identified
   conflicting test contracts need the owner decision in TEST_SUPERSESSION_PROPOSAL.
8. Live closure requires genuine original-client 489 input, authoritative physical
   hits and death/reward/respawn, completed original receivers, visual inspection,
   and recorded device/DB restoration. A type-7 mechanism or generated request never
   satisfies this gate. Live limitations are reported without inflating evidence.

All eight gates are required for milestone closure. An environment refusal does not
remove a gate. Partial implemented/verified progress must be labelled incomplete.

## Source facts and dependencies

CONFIRMED source facts, read as text or literal AST only:

| Path in `recovered-client/original/py/` | Required facts |
|---|---|
| `cef81819.py`, `f4e6c5de.py`, `85d433af.py`, `6618fc92.py` | Original attack controls, 489 owner/data, command target and chase; hero snapshots and 5-unit current-distance tolerance. |
| `7640e35a.py`, `2a30e8a2.py`, `f3484e0b.py` | Three attack animations, primary at hit <=2*distance, secondary fan excluding primary/buildings. |
| `8abb5d16.py`, `7d81771c.py` | Hostile selection, dead/space/type/selection filtering, distance sorting, target-only model radius in unit distance, center distance for assist rewards. |
| `977033b8.py` | Physical resistance/truncation and soldier-only DirectKill. Hero HP must not get the soldier execution threshold. |
| `7d99c710.py`, `edeeb57f.py` | Inclusive damage-assist history, KDA, combo/kill-event ordering, per-combat streak suppression, damage-time combat entry. |
| `6832c884.py`, `61ccb70a.py` | Assist reward loop before killer, gold before EXP, death drain, respawn, strict >5000 ms combat inactivity in 500_2. |
| `d05580fa.py`, `0b07e1c4.py` | Input-frame recent position deque, max length 3. |
| `d52f40e4.py`, existing extracted hero death/economy data | Numeric constants, bounty rows, level differences, share ratios, respawn times. |

Dependency graph: original 489 -> owner lane -> target resolve/filter -> range/chase
-> existing cast/animation hit -> physical calculation per victim -> shared health
and death queues -> assists/rewards -> statistics/461 -> 248/251 -> next-frame 249
-> match 500_1 -> 247. Damage statistics -> 500_2 -> later streak eligibility.
There is no dependency on 7I towers, 7M bots, wave spawning or new transport.

CONFIRMED project baseline: 7H-1 guards verify 82 current pins; historical protected
inventory contains 1542 paths. Existing 3 hero candidates and 15 economy scenarios /
1427 frames reproduce exactly before changes. Accepted latest test record is
649/648/N1 with zero exclusions; a fresh full run is still required.

UNKNOWN: original dedicated-server behavior; external scheduler ties; exact native
fan boundary/radius semantics until ARM64 investigation/probe. Project secondary
selection geometry must be explicitly labelled reconstructed if no exact probe is
available. No ARMv7 evidence is acceptable. Native tools must hash-gate ARM64 image
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.

## Ownership and production changes

Use `CombatDamage.heroes`, its single lock, existing attack state, `MatchEconomy`,
`MatchRuntime.lanes` and journal. Add only required per-hero snapshot/combo/combat
fields; no alternative health/economy stores, clocks, GUIDs or delivery queues.

Planned production edits: `attack_input.py` (resolve heroes as well as soldier),
`basic_attack.py` (hero validation/range, bounded chase, secondary hits),
`combat_damage.py` (hero target attributes, physical multi-hit, assists/repeats,
death/respawn lane synchronization), `hero_lifecycle.py` (source pure calculations),
`match_runtime.py` (500_2 and input snapshots), `gameplay_start.py` (dead input gate)
and minimal derived data if required. Every changed pin gets a reason and exact
before/after digest in a new manifest. Operational README changes only if warranted.

Packet order: existing facing/stop -> 85 -> 183 -> animation hit damage 252/253 ->
assist EXP/level-up chain -> killer EXP/level-up -> 461 -> 248 -> 251; 249 next frame;
247 at source countdown phase. Combined FX/vision retain existing flush order.
Damage, EXP, death, KDA and respawn are ALL scope, owner spell-point state RECIPIENT,
attack vision FACTION. Source hit-by-hero owner notification must be investigated
before claiming notification completeness. No socket I/O under match locks.
Coincident death drains before regen/salary/235, with pre-salary reward levels.

## Verification and historical contracts

New tests cover authentic decoding/ownership, both factions, stale identity, dead
and selection state, range and timing boundaries, moving target/windup, cooldown,
chase/stop/blocked terrain, independent secondary victims, double lethal hits,
repeat bounty and combo boundaries, third+ streak/combat expiration, shutdown,
damaging vs proximity assists, dead/distant recipients, integer splits/EXP growth,
human attack death/reborn recovery, salary ties, idempotence, concurrent drivers,
recipient cursors, disconnect/OVER/teardown and fresh matches.

The numeric oracle uses the pinned extracted tables and independently written
formulas, without importing production reward helpers. New golden scenarios cover
hero attack/repeat death, secondary swings, damaging/proximity assist and respawn.
Expected numerical checks precede candidate serialization; replay alone is not an
independent oracle. No old candidate is regenerated or overwritten.

Five known accepted-contract collisions are listed precisely in
TEST_SUPERSESSION_PROPOSAL.md. They must stay active until owner approval; no xfail,
skip or exclusion may disguise a collision. This is a policy gate, not a dependency
on later milestones. Other historical tests remain unchanged. A further collision
requires an explicit proposal/addendum.

## Live plan and environmental limits

Reuse byte-pinned 7H-1 guest watcher, retained-guest bridge, observer and reversible
device-session methods. New phase copies write only new phase evidence. Verify UI
screenshots before meaningful ADB gestures; dismiss Google chooser with Back/outside,
confirm existing guest and established privacy prompt, never authenticate another
account. No credential creation or change.

First try source controls and accessible movement. If geometry obstructs contact,
investigate one existing idle enemy's source-backed positioning fixture. Any fixture
must be disclosed, preserve genuine attacks/full HP/real entity identity and restore
device bytes. A material change to proof meaning needs owner approval before use.
No fabricated input, HP edits, controlled kill trigger or manually emitted kill UI.

Current environment: DB initially stopped. Start/status attempts encounter Windows
socket error 10013; normal escalation did not resolve it. No further equivalent
network retry or security workaround is authorized. ADB discovery is being checked
separately. Continue host-only work; full regression/live gates remain unmet until
normal tool permission permits them. Never reset the retained database.

## Exclusions and stop conditions

Excluded: other hero kits, spells/buffs/shields/interceptors, arbitrary target auto
reselection, general navigation/bots, towers/buildings/waves, collision mutations,
N1 repair, WAN backpressure, UDP/KCP, reconnect, persistent settlement/progression.
These exclusions do not remove hero melee, secondary heroes, repeat kills, assists,
minimum chase or organic client proof from the objective.

Ask only for a material scope/architecture change, additional accepted-contract
supersession, destructive/security-sensitive operation, or material fixture meaning
change. Ordinary implementation/debugging continues autonomously. If an unsupported
source dependency invalidates a required feature, preserve the evidence and work on
independent deliverables while recording the exact blocker.
