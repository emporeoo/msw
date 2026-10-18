# Phase 7H-2: organic hero combat

Date: 2026-10-18. Primary scoper/implementer: Codex. Implementation and bounded
verification are complete. The independent Opus review is complete, and its repairs are
applied (see [Independent review repairs](#independent-review-repairs) and
[FINAL_REVIEW.md](FINAL_REVIEW.md)). **The owner has closed the milestone:** the two-enemy
fixture is approved as a bounded mechanism proof, and no v5 device run is required
([owner_closure_decision.json](owner_closure_decision.json)). No staging, commit or push was performed. Original
dedicated-server parity is UNKNOWN.

## Independent review repairs

The review froze its findings before repairing them. It found four implementation and
test defects. All four are repaired, and no accepted test was superseded beyond the
five the owner approved.

- **R1 (HIGH).** The original joystick could not break a hero chase, and the chase step
  erased rocker input. Now an original rocker press or release more than 200 ms after
  the chase starts breaks the chase, as in source `moveRockerCooldown`/`moveSetRockerO`.
  Inside that cooldown the rocker input is ignored. The source nuance of a large
  direction change clearing the cooldown early is not modelled (INFERRED
  simplification).
- **R2 (LOW).** Rear-extension victims are now ordered from the rectangle centre, which
  is the ARM64 aggregate query centre.
- **R3 (LOW).** The stale 500_2 docstring is corrected.
- **R4 (LOW).** Three approved replacement definitions were strengthened to their
  approved proposal text.

The reviewer's own ARM64 exports also CONFIRM the rear rectangle's axis alignment
through `vector_to_euler`. Current pins: [implementation_pins_v5.json](implementation_pins_v5.json);
repair hashes: [review_repairs.json](review_repairs.json).

Current suite: [tests-opus-review-1.json](tests-opus-review-1.json) ran **697**,
with **696 successful** and N1 as the only expected failure. There were zero failures,
errors, skips or exclusions; real PostgreSQL was included. That is 692 plus five R1/R2
detection tests. All historical, 7H-1 and 7H-2 goldens replay byte-identically.

Live tier: attempt 4 ran on the v4 production bytes. Its log contains no rocker input
during any chase, and at most one secondary victim per hit. Its exercised path is
therefore unaffected by the repairs. That conclusion is INFERRED from code-path analysis;
no device run was made on the v5 bytes. The correlation was reproduced as
[verified-opus-correlation-1](live/verified-opus-correlation-1.json). The text below is
the implementer's original report; read its "final production bytes" statements as v4.

## Result and evidence tiers

| Deliverable | Result | Evidence tier |
|---|---|---|
| Original owned hero-target basic attack | Implemented for human Captain America 1001/current 100101, either registered faction | CONFIRMED source, integration and one original client |
| Timing, physical damage, secondary swing | Shared animation crossings, per-victim armor/HP/attribution, source fan plus rear extension | CONFIRMED source/static ARM64 and tests; central secondary hits live |
| Minimum chase | Existing human movement lane and static collision; stop/death/disconnect cancel intent | CONFIRMED integration and short original-client approach |
| Subsequent kills | First blood once, victim bounty rows, combos/streaks/shutdown and 500_2 combat reset | Two distinct enemy kills live; same-victim repeat cycles and third+ kills source/integration only |
| Assists and shares | Recent damaging assists distinct from proximity reward recipients; ordered multi-recipient gold/EXP/KDA | Damaging assists source/integration; four proximity recipients live |
| Death and reborn | Shared lifecycle, human intent/lane reset, full-HP faction-well return | Enemy lifecycle/receivers live; human recovery source/integration |

No direct HP edit, controlled type-7 damage, fabricated 489 or manual kill packet was
used in either successful organic live run. The disclosed initial-position fixture
is not proof of natural traversal between bases. Still screenshots show returned
models, not the complete respawn animation. See [unresolved.md](unresolved.md).

## Baseline, freeze and authorization

Entry was clean `main` at `c0979de702c851aaf5191ad02fd1af5d0c69b30e`.
The accepted 7H-1 record was verified as 649 run, 648 successful, sole expected
failure N1, no exclusions. Its 82 current pins and existing golden replays matched.
[baseline.json](baseline.json) inventories 1,542 protected historical analysis/test
paths. They remain byte-identical.

[SCOPING.md](SCOPING.md) and [scope_freeze.json](scope_freeze.json) were written at
11:39:24 UTC before production edits. Scope document SHA-256:
`3675f5b62a6eb751f1640d142431065e91573a92a98ca9b91cfcd9015c7f8c7e`.
The frozen initial environment refusal was subsequently resolved through normal
execution permissions, recorded in [SCOPING_ADDENDUM.md](SCOPING_ADDENDUM.md).
No required deliverable was removed or assigned an invented tower/bot dependency.

The owner explicitly approved the five replacements in
[TEST_SUPERSESSION_PROPOSAL.md](TEST_SUPERSESSION_PROPOSAL.md). The direct reply is
recorded in [owner_approval.json](owner_approval.json), SHA-256
`ab905b86717869741d5277d43fa9600a9d8f1f17e2a45ae3adad8c43c2a72350`.
No other accepted test contract was changed. Pre-approval failures are preserved.
[pin_supersession.json](pin_supersession.json) records exact before/after hashes,
per-file reasons, original test hashes and the approved five-case mapping.

## Source investigation and reconstruction decisions

[source_hashes.json](source_hashes.json) pins 87 recovered inputs. They were read
as source/data only. Literal extraction never imports recovered game modules.

| Source under `recovered-client/original/py/` | Relevant conclusion |
|---|---|
| `cef81819.py`, `f4e6c5de.py`, `85d433af.py`, `6618fc92.py` | Owned attack command, target selection, range snapshots and chase |
| `7640e35a.py`, `2a30e8a2.py`, `f3484e0b.py` | Three animations, hit crossings, primary hit range and secondary selection |
| `8abb5d16.py`, `7d81771c.py`, `2be7295f.py` | Valid hostile targets, distance sorting, sector plus rear rectangle |
| `977033b8.py` | Physical resistance/truncation; DirectKill is restricted to soldiers |
| `7d99c710.py`, `edeeb57f.py` | Inclusive 10 s damage history, KDA, combo/streak announcements |
| `6832c884.py`, `61ccb70a.py` | Assist grants before killer, death drain, reborn and strict combat inactivity |
| `d05580fa.py`, `0b07e1c4.py`, `d52f40e4.py` | Three-position deque, numeric constants and complete combat event list |

CONFIRMED source facts: hero start selection allows a recent target position inside
the attack threshold and a current-distance tolerance of five; the hit has a separate
twice-distance bound. Model radius belongs to the target. Recent damaging helpers
remain assist-eligible while distant or dead within the inclusive 10,000 ms window.
Proximity at center distance <=103 adds reward recipients without assist KDA.
Combo windows use strict comparisons; combat inactivity requires both damage times
plus 5,000 ms to be strictly below the current tick.

CONFIRMED static ARM64: Aggregate binding `0xa1c448`, vtable implementation
`0xa31eac`, fan `0xa324a0`, circle `0xa3266c`, rectangle `0xa318d0`.
The AddUnit/constructor trace links `model_radius` to unit+0x34. Fan radial reach
includes that radius, its angular bound is inclusive without angular expansion,
and rectangle half extents are each inflated by model radius. Source emits fan
selection before the rear 10-by-15 extension. All five supported hero models have
positive 5.5 radius. See [native trace](checkpoints/01-native-selection.md) and
[native_verified.json](native_verified.json).

All seven exports used read-only/noanalysis headless `arm64-final`, with logs confirming
discarded in-memory changes. Installed ELF SHA-256 is
`63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`;
mapped image SHA-256 is
`cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c`.
The interactive ARMv7 session was not used. A new executable native boundary
differential was not run. Float32 boundary tests validate the reconstruction,
not native runtime equivalence.

Project reconstruction decisions: retain the established 15 Hz authoritative
clock, collision steering and approved legacy combat-before-salary ordering.
Do not introduce route finding, alternate movement ownership or parallel health,
reward, packet or timer systems. Equivalence to external scheduling and original
dedicated-server behavior remains UNKNOWN. Static source/native interpretation
supports the bounded geometry; it does not prove arbitrary runtime geometry.

## Production changes and ownership

Five existing Python files changed; one derived JSON file was added.

- `attack_input.py`: resolve the genuine target registry under the match lock and
  preserve owned-command/dead-state checks.
- `basic_attack.py`: validate registered hero identities/attributes/factions,
  retain source cast timing/repeats, add existing-lane chase and secondary selection.
  Unsupported secondary damage branches reject before any victim's HP changes.
- `combat_damage.py`: authoritative hero physical damage, repeat settlement, damage
  assistants/proximity recipients, combat statistics and human death/reborn reset.
- `match_runtime.py`: invoke combat-status expiration in the existing reserved 500_2
  phase. `gameplay_start.py`: dead movement is inert while ping handling remains.
- `hero_combat_data.json`: restricted AST extraction of model radii and full event
  list. Existing `hero_lifecycle.py`, attack/economy/death data and scheduler architecture
  remain unchanged. The component README documents active operations.

State remains in match-owned `CombatDamage`, `BasicAttack`, `MatchEconomy`, lanes and
journal. Death cancels queued/cast/repeat/chase state, stops movement and preserves
lane ownership. Reborn resets the same movement/mapper position and trace at the well;
old intent cannot resume. Disconnect and OVER retain established guards.

Ordering: facing/stop, 85/183, animation damage 252/253, assisting EXP/level notifications,
killer EXP/level notifications, 461, 248, 251; 249 follows next frame; 247 follows the
source countdown phase. Gold precedes each recipient's EXP grant. Shared notifications
use the existing ALL journal, attack vision uses FACTION, and human 286/spell points
use RECIPIENT. No socket I/O was added under a match lock. A coincident kill settles
before salary/regeneration/sync according to the accepted reconstruction policy.

## Tests, oracle and golden integrity

Final [tests-approved-1.json](tests-approved-1.json), with
[implementation_pins_v4.json](implementation_pins_v4.json): **692 run, 691 successful,
N1 as the only expected failure, zero failures/errors/skips/unexpected successes,
zero exclusions. Real PostgreSQL tests included and passed.**

There are 43 new test methods. The 649 historical test slots remain present; exactly
five execute the approved replacement definitions in memory. Those five definitions
also run at their own new discovered IDs, so they are deliberately exercised twice,
not counted as additional unique new methods. The runner records the mapping and
restores original methods after execution. Every historical source file stays intact.

Coverage includes authentic decoding and both factions, stale identity, snapshot and
hit bounds, timing/297/duplicates, full-health organic death/reborn, native-derived
secondary boundaries and per-victim attribution, double lethals, fail-closed preflight,
chase/collision/death/disconnect/OVER/concurrency, repeated victim bounty, combo and
combat-status boundaries, dead/distant assistants, proximity/no KDA, integer shares,
recipient levels, shutdown/carry, salary ties and owner-only level-up state.

[combat_oracle.py](combat_oracle.py) independently uses `Fraction` over pinned source
tables for physical resistance, bounty/carry, integer gold sharing and recipient EXP.
It does not import production reward helpers. Numeric assertions run before golden
serialization; deterministic replay alone is not treated as an oracle.

| Replay | Preserved result |
|---|---|
| 15 accepted 7G-2B scenarios / 1,427 frames | `2df0c2dbc059ae731c0ca0e8482d99383d0d601522a09dcfaecd6ecdec497689` |
| Historical 7G-2B seal | `a7b6c4e06c0d3b2317b6e866dd6dbbe9d934bd1e27a3ba5062b6a4641f60218c` unchanged |
| Three accepted 7H-1 scenarios | `09e26578964e7a2089ba39d7f76a56b39dedbc39eaea26ed9160d20ea5364f4b` |
| Five new 7H-2 scenarios, candidates v1 and v2 identical | `6a16aa905e9c4c61709537e713d2afaa5470a46721ae11e5f4b4ec908a263022` |

New scenarios cover a full-health organic kill/reborn, primary/secondary hits, damaging
assist, proximity-only share and repeated-victim bounty cycles. The latter three use
controlled integration events and are explicitly mechanism tier, not live proof.

Preserved prior attempts: `full-1` ran 681, 581 successful, five contract failures,
94 error entries, N1. Restricted sockets/temp access caused most errors; a real
dead-enqueue regression was fixed before `full-2`. That full run had 681/675, five
contract failures, N1, zero errors/skips. Expanded `full-3` had 692/686, the exact same
five conflicts, N1, zero errors/skips. Approval activated only the proposed assertions;
none of these failed records was overwritten. Native exports and live runs were
separate evidence, not substitutes for the full regression.

## Autonomous original-client verification

Reused the accepted 7H-1 guest watcher, bridge, read-only observer and restore tooling
under a new phase namespace. Origin hashes are in [tooling_origin](live/tooling_origin.json).
The Google selector was dismissed with Back; retained guest and established privacy
prompts used standing authorization. No personal account or replacement credential
was selected. [FIXTURE_DESIGN.md](FIXTURE_DESIGN.md) specifies the opt-in initial x/z
override for existing enemies 16/17. Identity, full HP/armor, ordinary 245 construction,
combat input and source well respawn remain genuine.

Attempt 1 succeeded on an earlier implementation, with 10 authentic commands,
27 animation-hit callbacks, two kills, 166/166 receiver completions and zero errors.
Visible swing/HP and defeated models were recorded; reborn was off-screen.
Attempts 2/3 reached login/selection but missed the confirmation deadline, producing
Prompt 46 before gameplay. These setup failures and all restoration records remain
preserved. They are not counted as combat failures or successful live evidence.

Final **attempt 4** verifies the current runtime/data bytes, recorded in
[provenance](live/provenance-attempt-4.json):

- Original joystick moved the human away, then one attack-button tap produced
  authentic 489 commands, including normal client resends/retargeting. There were
  16 such commands. Nine reported `chasing`; first chase was tick 45333 and first
  cast tick 46133. No generated game input was injected by the driver.
- 27 physical animation-hit callbacks; secondary provenance is NORMAL_RANGE 7.
  Initial armor-based damage is 87 to Iron Man and 86 to Captain America.
- Enemy 17 died at tick 71400: killer +260 gold/+9 EXP, events `[16,31,19]`.
  Enemy 16 died at 72400: +200/+9, events `[2,31]`. Each kill also grants the four
  nearby allies +25 gold/+9 EXP each, without damaging-assist KDA.
- Original 253/461/248/251/249/247 handlers completed in victim order. Across tracked
  handlers, **161 entries and 161 completions**, zero traceback, observer or kill-banner
  errors. Full authoritative respawns left an empty reborn registry by tick 85466.
- Normal minimap press exposed the actual enemy well. Iron Man's returned model is
  clear; Captain America's returned label/full bar and partly occluded model share
  the well position. The final screenshot was taken after the bounded gateway ended,
  while the original client retained its rendered state. No camera/state injection
  or respawn relocation was used. The exact transition animation is not claimed.

[verified-attempt-4.json](live/verified-attempt-4.json) records 17 automated checks;
[visual-attempt-4.json](live/visual-attempt-4.json) records separate screenshot inspection.
Raw frames, logs, original screenshots and backups remain ignored under `private/`.
Damaging assists need another damaging participant for a comparable live proof; no
bot behavior or synthetic second player was introduced. Same-victim repeat kills,
third+ streaks and human death during an attack remain source/integration tier.

## Integrity, operations and handoff

All four device cleanups verified **113 document hashes**, runtime configuration,
APK/OBB/native/NPK byte identity, retained guest unchanged, overlay removal and client
stopped. Final retained DB comparison equals accepted 7H-1 closure: **2 accounts /
2 players**, public schema and migration unchanged. No reset occurred. The DB was
stopped again after testing. `dev_db status` returns failure after stop because that
command attempts a real SQL connection; `pg_ctl status` and listener checks verify
the stopped state separately. See environment-integrity.json and database-final.json.

The final publication audit checks every proposed non-ignored path, forbidden private
or binary content, credential patterns and exact retained credential/device identifiers.
It also rechecks the protected history, clean index and unchanged HEAD. No proprietary
source, raw captures or secrets are proposed for publication. Current acceptance uses
`run_tests_approved.py <fresh-label> --pins 4`; do not run historical phase runners.

No production edits followed the final approved suite or attempt 4. Documentation was
updated in HANDOFF, ROADMAP and the combat README; durable architecture/operating rules
did not change, so ARCHITECTURE and CLAUDE were not edited. See
[REVIEW_PACKAGE.md](REVIEW_PACKAGE.md) and [OPUS_REVIEW_PROMPT.md](OPUS_REVIEW_PROMPT.md).
