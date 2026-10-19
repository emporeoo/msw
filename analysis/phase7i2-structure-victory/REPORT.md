# Phase 7I-2 implementation candidate

**Independently reviewed; owner-authorized F1/F2 correction applied; awaiting owner
acceptance.** Source-derived reconstruction with original-client staged mechanism
proofs. No original dedicated-server parity claim. Not owner-accepted, staged,
committed or pushed. No 7J work was started.

The candidate below was reviewed in `FINAL_REVIEW.md`, and its pre-correction text is
preserved in `checkpoints/pre-correction/`. The owner then authorized Option B, a bounded
correction (`owner_approval_v3.json`). See "Correction pass" below. Where this report
and `SCOPING.md` disagree, `SCOPING_ADDENDUM_v1.md` governs.

## Authority and baseline

The owner requested execution of the supplied 7I-2 prompt. Actual entry was clean
`main` at `3b47b2a0936a527c448855bd562278973ee9361b`, containing the reviewed 7I-1
closure. The owner explicitly accepted 7I-1 in this chat. The contrary acceptance and
Git prose in the entry HANDOFF/ROADMAP was stale. `entry.json` records the actual
baseline and protects 1,700 historical analysis/test paths.

Source scoping preceded production edits. `SCOPING.md`, `source_hashes.json` and
`scope_freeze_v2.json` are the active frozen contract. The first scope checkpoint
and earlier freeze remain preserved. The governing Phase 7 master scope is unchanged.

Two explicit owner decisions refine the supplied prompt:

1. Include confirmed map spell 10016 behavior and authorize one versioned defence
   test successor, preserving its original (`owner_approval.json`).
2. Authorize the bounded eight further successors and current-world stream seal
   proposed in `CONTRACT_CONFLICT.md` (`owner_approval_v2.json`).

Thus nine 7I-2 historical slots change under explicit authority, in addition to the
five accepted 7H-2 slots. This is an exception to the prompt's original zero-new-
supersession and byte-identical current-world replay gates. The proposal and earlier
scope prose describe their state when written; the later approval governs them.

## Source contract and implementation

CONFIRMED here means recovered-client source or an explicitly named observed tier.
The proprietary source files are read as text/data, never executed as host game code.
All 27 source/helper/data inputs are SHA-256 gated by `source_hashes.json`.
`extract_structure_data.py` reproduces the bounded derived `structure_data.json`.

| Contract | Source under recovered-client/original/py | Implementation |
|---|---|---|
| Same-lane prerequisites and source-ordered removal | `1a331826.py:145-220` | `structure_combat.py`, existing building lifecycle callback |
| Protection 100036, template 104; well template 102 | `8b1f8dec.py`, `747f619f.py`, `6832c884.py:1499-1501` | Shared GUID allocator for chain keys; well keys 41/42 |
| Map spell 10016 | `02cb45cc.py:190`, `0efc1434.py:81`, `bc59530a.py`, `3054e21d.py:125` | Permanent faction-1 building damage_reduce pctr .2 |
| Well attack 207510/207610 | `3f1f4d42.py`, well unit/spell rows | Existing TowerCombat target, stack, bullet and hero death path |
| Map well healing | `2a7b0d3f.py:256-365` | 200 ms membership, delayed 500 ms 10% HP/mana healing on shared clock |
| Base stats and health regeneration | Unit rows 4054/4062; existing attribute regeneration path | Shared building HP and 500_3 phase |
| Base lethal ordering and KILL_BASE | `6832c884.py:724-782`, `916b9d2b.py:358-370`, `d52f40e4.py` | Settlement, unlock/release/248, then existing MatchEnd with reason 1 |
| Unit references and original receivers | `7bee0c97.py:12-35`, `5c357121.py`, `a5449be1.py`, `01913d0a.py`, `b5abcd99.py` | ExtType 43 unit parameters; receiver-aware tests and live completion |

The graph is faction 1: 23 -> 22 -> 21, 30 -> 29 -> 28, 37 -> 36 -> 35,
base 27 with [21,35,28]; faction 2: 24 -> 25 -> 26, 31 -> 32 -> 33,
38 -> 39 -> 40, base 34 with [26,40,33]. Every current all_pre_die is false:
**one** dead tier-3 tower unlocks its base. Other lanes retain protection.
Doors (65) do not participate. The 12 BUILDING_FLAG (66) pedestals with a predecessor
are protected too and unlock with it (correction F1). Wells remain immune and cannot be attacked.

Map spell 10016 is no longer UNKNOWN. It reads only buff_id[0], 100161, and adds
permanent .2 damage_reduce pctr to all faction-1 buildings. The second listed buff
100162 is unused by that code. Its periodic soldier branch is documented but cannot
run before soldiers/waves exist. It changes neither dependencies nor victory mapping.
Tier-3 tower_passive1 is a cosmetic opening trigger, not another numerical shield.

Bases have HP 11000, armor 200, .8 no-soldier reduction and health_regen 500.
Their existing tower attack pipeline uses AD 640 + 36*int(level/2), speed .83 and
radius 90. Wells use AD 9999, radius 55, speed .83, physical damage plus the merged
2% max-HP real addition, and the same .4 stack increment, three-stack cap and 3000 ms
refresh. Flight, sight and native trigger boundaries retain the disclosed inferred models.

Healing applies only to allied heroes strictly inside the source circles at
(-500,-500,70) and (500,500,70). Entry sends 408, then the first heal waits 500 ms.
NO_REGEN/fake-dead/dead guards and maximum health/resource caps are tested. Well
healing, hostile well attacks, fountain speed and well respawn remain separate owners.

Production changes are limited to the combat gateway: new `structure_combat.py`
and `structure_data.json`; extensions in `tower_combat.py`, `building_entities.py`,
`combat_damage.py`, `match_runtime.py`, `match_end.py`, `static_world.py` and
`paired_match.py`. Ordinary world startup enables the new component. Narrow historical
TowerCombat fixtures retain their explicitly smaller component scope. There is one
match clock, lock, HP store, allocator and journal. No new socket route or interpreter.

## Wire and outcome ordering

| Opcode | Arguments before opcode | Original receiver obligation |
|---|---|---|
| 669 | unit ref, integer buff key, template integer | immuneAdd |
| 670 | unit ref, same integer key | immuneDel |
| 408 | unit ref, bool | is_in_well |
| 259 | unit ref, integer HP, integer cure | existing cure receiver |
| 230 | 1, None, base ref, [losing faction], result dict | existing game-over/results path |
| 661 | unit ref, unit ref (caster), 100036, integer key, -tick (0), 0, 1, None, False, None | AddBuffFromProto (`buff_info_dict`); right after its 669 (correction F2) |
| 662 | unit ref, 100036, integer key, unit ref (caster) | DelBuffFromProto; right after its 670 (correction F2) |

Unit refs use ExtType 43 decimal GUID bytes. They are not interchangeable with bare
integers. Existing 461 and 462 wire contracts remain unchanged. Lethal settlement
and 462 precede dependency removal; removal precedes the building's 248. Base 248
precedes 230. No deferred base 249 is sent. OVER freezes simulation before further
phase work, records the result once, and schedules shutdown at over_tick + 3000.
Surrender retains its existing reason and path. SQL progression/settlement is absent.

## Verification

Final record after the correction: `tests-correction-final.json`, **795 run / 794
successful / N1 sole expected failure**, real PostgreSQL. No failures, errors, skips,
unexpected successes or exclusions. `implementation_pins_v7.json` is the active pin.
The pre-correction records (`tests-review-candidate-1.json`, 791/790/N1, pins v5, and
the independent `tests-opus-independent-review.json`) are preserved unchanged.

The 32 newly discovered methods cover source extraction/math, both graphs, invalid
and duplicate deaths, protected actual input and hit revalidation, well attack/heal
guards, base regeneration, actual 489 chase/hit/lethal, receiver shape, paired lethal
candidates and cursors, cleanup/freeze, result/hall/new allocation and the nine approved
successors. Those nine successors also run at their authorized historical slots.
Unchanged historical tests cover malformed packets, surrender, 461/462 and bullets.

Current-world golden after the correction: `golden_structures_v2.json`, all 15
scenarios, SHA-256 `52bb4f63cff9d6f4ad8aa656c13676b5f70507a01e7005e2af9bd4de4dc0fafb`,
from `golden_structures_v2.py`. It holds 28 x 669 and 26 x 661 per world, checked by
in-hook adjacency assertions.

The v1 seal `2e7373433d4da8300ba39ecf4e3f38963abafa3f0b0d7229e05f8e594ed400f1` and its
generator are preserved but no longer describe production. v1 includes the required
669/408 traffic without opcode filtering. The earlier
15-scenario seal reproduces under explicit pre-structure component isolation and is
**not** claimed as current production bytes. Three 7H-1 scenario bodies, five 7H-2
and four 7I-1 component goldens reproduce unchanged. Independent salary/phase and
receiver-shape checks accompany the new seal. Independent review must assess its oracle.

Preserved diagnostics: baseline 759/758/N1; development-1 exposed the real
kill_tower/base API regression, repaired with a separate kill_base entry; development-2
exposed recursive successor binding, repaired by capturing original methods before
in-memory replacement; development-3 passed 789/788/N1 before the final two tests.
No failed record or original assertion was overwritten to obtain a pass.

Native probes were not rerun or added: no demonstrated native blocker required them.
This is one-client live evidence, not a two-client live run. Unit/integration evidence
does not establish dedicated-server behavior or natural full-health match balance.

## Original Android client proof

`live-proof.json` is verified by `analyze_live.py` against ignored raw receiver logs,
server state/events, UI actions and screenshots. Attempt 9 used one retained guest,
one gateway process, two entered allocations, original APK/OBB/NPK and the exact ARM64
image `63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f`.

CONFIRMED in that original client:

- Sixteen initial immunity notifications per allocation completed in the original
  receivers. Unlocks 25/26/34 removed the exact initial buff keys 68/69/75.
- Actual client melee killed 24,25,26 at ticks 258933,269533,366933 and base 34 at
  861000. Each lethal health application reached the production path from client
  input. Destroy banners/reward popups rendered; base destruction rendered.
- Reason 1, None, base unit 34, losing faction [2] completed the original 230
  receiver once. The results screen showed **WIN**. Leave released the allocation,
  returned to the lobby, and requeue entered a fresh map without a gateway restart.
- The +3000 deadline was 864000; the first observed shutdown poll was 864005.
  Its trace records the scheduled shutdown at 864000, exactly once.
- Well 41 killed enemy hero 16 through the original death/461 receivers. Ally 12
  received five delayed cure notifications per allocation and reached full health.
  These well observations are packet/client-state proof, not a claim about an
  off-screen healing animation.
- In allocation 2, two attack-button attempts near protected 25 left its original
  client HP at 7500, predecessor 24 alive at 5000 and attack_select immunity present.
  This is client selection refusal; no hostile 489 was fabricated. Server-side
  rejection of an explicit protected-target request is separately integration-tested.
- All tracked receiver entries completed, with zero observer errors.

The fixture changes main/ally/enemy initial positions, starts ally 12 at half health,
and sets each unprotected objective to HP 1 immediately before its actual client melee
health application. **No prerequisite deaths were staged.** No attack input was injected,
damage formula altered, game-over notification injected or victory helper invoked by
the driver. The hero died to the base during the first approach, respawned and walked
back with full health before the successful base hit. This proves mechanisms, not a
naturally played full-health match. Existing skeletal result KDA/objective statistics
remain visibly incomplete and are not promoted to parity claims.

Earlier attempts are preserved: 1 used the wrong UI mode and was correctly refused;
2/8 expired during selection; 3/5 reached combat but their observation windows expired
before the chain finished; 4 expired before login during interruption; 6/7 exposed the
analysis watcher's four-minute lifetime. The phase-local gateway/watcher windows were
extended to four hours, with all identity/fresh-epoch predicates intact. Selection
gestures were grouped to avoid control delays exceeding the real 40-second deadline.
Production clocks, selection periods and stock capture duration were not changed.

## Integrity and closure

Every attempt has `live/device_integrity-attempt-N.json`: all 113 retained document
hashes, neox.xml, APK/OBB/native and NPKs identical; guest unchanged; overlay removed;
client stopped. Raw material stays ignored under `private/`.

PostgreSQL was healthy/running at entry and is left healthy/running. Two accounts,
two players, schema and migration set are unchanged. `database-final.json` reproduces
all account/player/migration row fingerprints from `database-live-baseline.json`.
`database-after.json` is a preserved diagnostic using the wrong serialization format;
its unmatched hashes were not evidence of row changes. The exact original format was
recovered and reproduced by `check_database.py`. No reset or persistent settlement.

`publication-audit.json` records protected/source checks, private-file exclusions,
secret audit and clean index. Canonical docs now describe 7I-1 acceptance and the 7I-2
review candidate. CLAUDE, ARCHITECTURE and historical evidence remain unchanged.
The unrelated untracked `analysis/research/` directory is outside this work and must
not be included by a broad add. Suggested inclusion: only the listed production/test
changes, this phase's public files, HANDOFF, ROADMAP and combat README. Inspect first;
the owner performs Git operations.

## Correction pass (owner-authorized Option B: F1 and F2)

Authority: `owner_approval_v3.json`. Contract: `SCOPING_ADDENDUM_v1.md`. F3 and every
unrelated native limit are excluded.

### F1 and F2

- **F1.** `InitTowersAttackOrder` skips only BUILDING_DOOR (65) and BUILDING_GOD (67).
  The pedestals are BUILDING_FLAG (66), so the 12 with a predecessor are now protected:
  45, 46, 49, 50, 51, 52, 55, 56, 57, 58, 61, 62.
  - Keys are allocated after the 14 chain keys, in ascending order.
  - Each pedestal unlocks with its predecessor, after that predecessor's other post-tower
    (for example, tower 22 unlocks 21, then 45).
- **F2.** The `notify_client` protection buff now sends 661 right after each 669, and 662
  right after each 670. Both are ALL-scoped.
  - Bytecode shows `NotifyAddBuff`'s `NewPackParams` never trims, so all ten arguments
    are sent.

### Changes

- **Production.** `structure_combat.py` only. The skip rule and the two notices; no other
  behaviour changes.
- **7I-2 candidate tests.**
  - One assertion in `test_exact_initial_graph_and_immunity_wire` changed from 16 to 28
    immunities, with the pedestal graph added.
  - Four `CorrectionTests` were added: skip rule; pairing and order; unlock order;
    receiver arity and types parsed from the hash-gated original receiver source.
- **Successors.** The same eight historical slots now map to
  `test_phase7i2_contracts_v2`. Four bodies change: frame and notice counts, and the v2
  stream seal. Four are renamed only.
  - `test_phase7i2_contracts_v1.py` is preserved byte-identically in
    `checkpoints/pre-correction/` and is no longer discovered.
  - The defence slot and the five 7H-2 slots are unchanged. The total stays 9 + 5 slots.
  - No historical original, accepted golden or pin changed.
- **Runner.** Loads approval v3 (after verifying v2), the v2 seal and pins v7. Its prior
  bytes are preserved in `checkpoints/pre-correction/`.

### Development evidence

`tests-correction-dev-1.json` (pins v6) was 795/794/N1 with `golden_error` null. Before
the expectations were updated, the correction failed exactly five assertions:

- the one candidate assertion;
- the four affected successors.

That matched the predicted F1/F2 consequences, and no other contract changed.

### Independent stream oracle

`opus_review_oracle_v2.py` / `opus-review-oracle-v2.json` compares the v2 seal, minus
only the added notices, with the isolated historical replay. Frame names and counts are
identical. The only residual is a uniform +26 GUID shift (binary +26; ASCII decimal
66 -> 92).

### Original-client live check (`correction-1`)

Setup:

- one retained guest and one gateway;
- the same disclosed position fixture as attempt 9;
- HP set to 1 only for tower 24, immediately before an actual client melee hit;
- no injected notification or attack.

`analyze_live_correction.py` seals `live-proof-correction-1.json`. CONFIRMED:

- 28 x 669 and 26 x 661 completed in the original receivers (ENTER = DONE), with zero
  observer errors.
- The client `buff_info_dict` held `{key: 100036}` and `immune_tmpl {key: 104}` for
  sampled chain buildings and pedestals 45, 46, 49 and 50.
- Tower 24's death produced 462, cure 248, 670/662 for 25, 670/662 for 49, then 248 for 24.
- Afterwards both 25 and 49 had empty `buff_info_dict` and `immune_tmpl`.

The device restored 113 documents, configs and packages byte-identically, and the
retained guest is unchanged (`live/device_integrity-correction-1.json`).

**Procedural note.** During login, early taps opened the Google account chooser and then
its sign-in page. Both were dismissed with Back, without selecting or entering any
account. The guest proofs show the SDK identity was absent.

**Observed F3 limit.** The client's `immune_tmpl` holds only protection keys. Default
(key = GUID) immunities for towers and pedestals are absent. So after unlock, pedestal 49
has no client immunity, where source would keep its default 104. This existed before the
correction (pedestals then had none at all) and remains under excluded F3.

Carried limits are in `unresolved.md`. Next action: owner acceptance decision on the
corrected candidate. Do not begin the next phase.
