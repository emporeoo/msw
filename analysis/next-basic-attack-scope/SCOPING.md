# Next basic attack milestone: scoping only

2026-10-17. Baseline: `43610220b134c4ef8682dc51fe90df3385257960`.

## 1. Recommendation

**Recommend Phase 7F-2: one organic melee basic-attack path.**

**Goal:** Let the retained human Captain America initiate normal attacks through the
original client's attack control against one stationary, in-range enemy 4039, with
source-derived validation, animation events, physical damage and repeat timing, then
reuse 7F-1's authoritative HP, death and once-only reward path.

Choose **candidate A**, restricted to hero **1001**, level **1**, unswitched `atk1`
**100101**, and one faction-2 **4039**, level **0**, initially **1226 HP**. The accepted
single-client attacker is unit GUID **11**, faction 1. Allocate the target normally;
**72 was the earlier live result, not a required identity**. Fixture placement remains
controlled. Attack initiation and subsequent hits must come from real client intent
and its source-backed server repeat state, without analysis damage submissions.

**INFERRED feasibility:** true organic input is feasible next. The Python source
resolves the request, command, animation-event and damage paths. No concrete missing
UI prerequisite was found. **UNKNOWN until live proof:** this particular fixture's
natural selection and the new server notifications in the retained client. Do not
describe either as already demonstrated by 7F-1.

Physical calculation, windup/hit events, a bounded auto-attack loop and NB-1 hardening
belong inside this phase. Chase, additional victims and general spells do not.
This report is a proposal, not implementation authorization or an active milestone.

### Preconditions and evidence status

**CONFIRMED:** HEAD `4361022` commits 7F-1 and its independent review/closure artifacts.
Initial `git status --porcelain=v1 --untracked-files=normal` was empty. HANDOFF's
uncommitted wording was stale. It receives only a factual committed-status/next-action
correction; no implementation progress is recorded.

Read the canonical operating, state, roadmap, architecture and combat operations docs,
the complete requested 7F-1 text evidence, accepted/review test records, manifests and
the previous combat scoping report. Historical REPORT/REVIEW_PACKAGE pre-review headers
are superseded by FINAL_REVIEW, not evidence that review is missing.

All **54 source, 4 data/reader, 14 tool, 9 implementation/test and 53 inherited-test**
locks match current bytes. Both observer hashes also match. See [evidence.json](evidence.json).
[source_hashes.json](source_hashes.json) records the specific sources needed for this
proposal, including inherited dependencies. No recovered Python was imported or run;
table inspection used the existing restricted AST/literal/arithmetic readers.

**CONFIRMED accepted baseline, not a fresh rerun:** 418 tests, 417 pass, one intentional
N1 expected failure; 298 combat, 101 dev gateway, 19 PostgreSQL. Both `tests.json` and
`tests-review.json` agree. No suite, device run, database operation or native probe was
performed in this pass. All gameplay conclusions below are recovered-source contracts
unless explicitly identified as baseline live evidence. Dedicated-server parity is
**UNKNOWN** throughout.

## 2. Why this boundary

**INFERRED engineering judgment:** input capture alone would prove a request without
combat. A fixed type-7 hit after a real button press would still fail to execute this
hero's configured attack. The narrow physical branch is small enough that such a
substitution buys little and weakens the result. An instant HP decrement would omit
the source's hit event.

Conversely, implementing arbitrary heroes, full buff/event execution, AI, projectiles,
pathfinding or every target-selection mode would add independent systems. The isolated
fixture keeps those branches inactive and explicitly unsupported. One concrete attack
controller and a narrow physical adapter are sufficient; a generic spell interpreter,
component framework or combat event bus is unnecessary.

The source enables `SERVER_AUTO_ATTACK`. After receiving 85, the client records the
target and suppresses redundant same-target automatic sends. A deliberately one-shot
server that waits for another packet could stall after its first hit. Thus "one path"
means one attacker/target pair, including its repeat/cancel behavior, not an invented
one-hit-only attack mode. Repeating it through one death is a small extension of the
same path and exercises the existing reward integration.

## 3. Client attack-input path

**CONFIRMED:** this is an input notification over the existing combat transport, not
a new damage RPC, protobuf command type, client frame simulation or target-lock-only
protocol. Recovered files below resolve under `recovered-client/original/py/`.

```text
original attack button: AttackComp.OnAttackSpellButtonDown / CommonPressAttack
  -> AutoAttackVisual.SelectAttackTarget -> SendAttackCmd(target, is_btn=True)
  -> InputVisual.SetInputAction(BTN_SPELL, ('atk1', target.guid))
       INPUT_ACTION_MAP: 'atk1' -> 1
  -> NotifyManager.NotifyServer -> existing combat notify transport
       gate 7, NotifyMessage protobuf field 1: MessagePack [..., 489]
  -> NotifySetInputAction.RunNotify(unit, atype, data, auto_cast, ...)
       decode slot 1 -> 'atk1'; build InputAction
  -> core_env.cmd_system.AppendInputCommand -> _ConvertSpell
       resolve owned hero's slot, current spell and target GUID
  -> queued SpellCommand_Direction -> _ProcSpellCommand
       caster/target checks, range, cooldown, auto-attack ownership
  -> SpellSystem.CommandCastSpell -> StartCastSpell
       face target, stop normal movement; NotifySpellStart 85
  -> common_close_atk.SpellStart -> Action_PlayMainAnimation
       NotifyPlaySpellImpl 183; register source animation events
  -> server animation 'hit' -> common_close_atk.SpellHit
  -> Action_DealDamage(type=PHYSIC 1) -> DealDamage -> DoModifyHealth
  -> existing damage flush -> death drain -> 258/248 -> later 249; 235 retains reward
```

The active path is **`cmd_system.py` (`6618fc92`)**, not the similarly named older
`command_system.py` (`719d4c9a`). `CoreGameUpdateFrame` calls `cmd_system.UpdateFrame_Command`;
`CoreGameInputUpdate` calls `auto_attack_system.UpdateFrame_AutoAttack`. Both systems
are constructed in `combat_env.py`. Avoid reconstructing from legacy command classes
merely because their names look relevant.

### Exact request contract

For a stationary ordinary attack, the sender supplies the seven arguments followed
by the opcode:

```text
[EXT43(owned_hero), 3, [1, target_guid], false, null, true, null, 489]
```

`EXT43` is the existing unit-reference encoding with the decimal GUID bytes. The
target in the nested data list is a **raw integer GUID**, not another extension.
`auto_cast=false` is the sender's default and does not disable the server's normal
auto-attack system. The ordinary two-item form carries no explicit spell ID, world
position, direction, client timestamp or sequence number. Timing comes from server
receipt and the authoritative scheduler. Do not invent a network sequence field.

The generic BTN_SPELL sender also supports four data items:
`[current_spell_id, mapped_slot, target_guid, BIN('')]` for unit targeting, or
`[current_spell_id, mapped_slot, int(x*100), int(z*100)]` for position targeting.
The ordinary `SendAttackCmd` uses the two-item form. Scope the observed form first;
do not require all skill/position forms to implement this attack. Reject unsupported
forms explicitly, retaining existing movement decoding behavior.

| Input or state | Source distinction and phase treatment |
|---|---|
| Normal attack | Action 3, slot token 1, resolved spell type NORMAL 1; only current 100101 is executable |
| Skills | Action 3 with other slots, or equipment/charge actions 4/5; no execution in this phase |
| Empty attack | Action 6 with no chosen target; no invented damage or server-selected unrelated victim |
| Move | Existing actions 1/2; must participate in attack movement/recovery rules |
| Target lock | Separate 516 `NotifySelectLockTarget(main_unit, lock_unit)`; records lock, does not start a spell |
| Stop repeating | Separate **297 `NotifyLeftAutoAttack(unit)`**; removes server auto-attack ownership |
| Server-requested stop | 118 `NotifyStopAutoAttack()` makes the client stop and can cause a 297 response; not the client's attack request |

Source: `cef81819:34-74`, `33fe9af6:157-291,387-402`, `f4e6c5de:26-73`,
`85d433af:253-327,571-576`, `01913d0a:1988-1995`, `d52f40e4:1419-1429,6490-6494`,
`6618fc92:79-147,596-681`; wire envelope reuses accepted movement/notify evidence.

`btn_info` is optional. The normal stopped attack sends none. Source can send
`{'nc': False}` when attacking while moving without chase enabled. The current
`Movement.valid_input_metadata` only accepts a different three-integer button record.
The new attack decoder must handle the actual supported metadata independently or
extend validation carefully; it must not weaken ownership, numeric or movement checks.
Null-unit `RE_SEND_DATA` notifications remain silent no-ops and never execute attacks.

## 4. Smallest attack state machine

All rules in this table are **CONFIRMED source behavior** unless marked as a bounded
phase restriction. Preserve the original command order, rather than treating every
new packet as a fresh hit timer.

| Transition or edge | Required behavior / boundary |
|---|---|
| Acquire | Original UI selects the fixture. Server resolves its exact match-owned identity and the owned caster's current atk1. With one eligible fixture there is no reason to implement ranked selection of arbitrary targets |
| Validate | Caster alive/attack enabled; target registered, alive, hostile, selectable and in the same supported space. Require root layer and the declared inactive modifiers/guards. Different-layer rejection is a bounded restriction, not a discovered universal source rule |
| Range at command | `_IsDistanceOk` must pass. Out-of-range normally requests chase. This implementation explicitly reports unsupported out-of-range/chase and starts no spell, cooldown or damage |
| Face/start | Hero faces the target immediately (`need_rotate=False` for this hero). Stop normal movement, allocate an individual cast GUID, enter SPELL/MAIN_CAST and send 85 then 183 |
| Windup | Advance source animation time; no damage before its `hit` event. Preserve a specific cast/target identity, not a mutable latest-target pointer |
| Hit | `SpellHit` returns if target absent/dead; checks its wider hit distance, then performs physical damage and the default hit presentation/vision path |
| Recovery | Source `break` event changes MAIN_CAST to POST_CAST. Source `end` ends the spell. A subsequent allowed command can replace post-cast before full animation end |
| Cooldown | Start attack cooldown from `Action_PlayMainAnimation`. Repeated input cannot reset it or create overlapping hits. Server repeats only when the attack is allowed again |
| Repeat | Retain one auto-attack target. Revalidate every subsequent cast. Clean up on death, explicit 297 or supported movement cancellation |
| Move during windup | Ordinary movement cannot break this stationary attack during MAIN_CAST. A move request is not automatically a pre-hit cancel. Keep actual movement blocked while source requires it |
| Move during recovery | May interrupt POST_CAST and resume ordinary steering. `LeftAutoAttack(unit, accept_time)` has the **170 ms** early-rocker exception; direct 297 has no tick exception |
| Stop during windup | 297 stops future repeats; its source receiver does **not** cancel the current spell or refund its cooldown. A valid pending hit can still land |
| Repeated clicks | Respect cooldown and command priority. Do not queue one guaranteed hit per click. Same-priority attacks do not interrupt MAIN_CAST; higher/general skill replacement is deferred |
| Retarget | Source can update the auto target before a current spell can be replaced. Pending cast keeps its original target. This phase permits only the fixture as a damage victim; invalid/friendly/unsupported requests cannot transfer a pending hit |
| Death during windup | No damage, payout or resurrection from the later callback; finish/cancel cast state safely and stop repeats on the dead target |
| Target leaves range | At hit the source uses **twice** spell distance, not the stricter start distance. Test that difference even though the live fixture is stationary |
| Visibility changes | Selection/repeat selection uses sight/grass rules as described below. `SpellHit` itself does not perform another general selection or fog query. Do not claim source cancels an accepted windup merely on lost visibility |
| Teardown | Remove that peer's future attack intent and invalidate its callbacks. Preserve other peer/match state; final teardown clears everything |

Source: `6618fc92:196-298,358-429,464-565`, `11aca73e:27-103`,
`a5e7d797:374-453,479-540,556-619,991-1028,1178-1211`, `e650c5e3:30-99,304-343`,
`7640e35a:7-35`. Disconnect cancellation is an explicit bounded runtime policy because
the existing replacement has no takeover AI; do not claim original disconnect parity.

Source `_GetSpellTarget` can fall back to `SmartSelectTarget` after an invalid or dead
requested target. The single-fixture implementation should reject such requests instead
of silently selecting another unit. That is an explicit bounded restriction, not a
claim that the original server always rejected every invalid requested target.

**Required now:** state/identity, selection validation, separate start/hit range,
windup, recovery, cooldown, repeat, ordinary movement integration, 297, idempotence.
**Source-backed but deferred:** chase, smart retargeting among multiple units, skill
priority/cache combinations, force movement, stun/buff implementation and special attacks.
Reject unsupported active states instead of approximating them.
**Presentation:** model transition blending, lock rings and floating-text cosmetics
are client-owned. Server 85/183/84 are necessary for the ordinary client attack state,
animation and cleanup. A general animation engine is unnecessary; source event timing
for this hero is necessary.

## 5. Real basic-attack source/configuration

| Property | CONFIRMED source value and implication |
|---|---|
| Hero | HeroUnitProto 1001, level 1, model 1100101, melee `atk_type=0` |
| Normal slot | `atk1=100101`; csSpellProto code `common_close_atk`, NORMAL 1, TARGET 2 |
| Damage proto | PHYSIC **1**, no explicit base; `self_bonus` source **20**, power `lambda level: 1`, `is_aoe=False` |
| Attack stat | Hero base `atk_damage=100.0`; current startup mod 100000, ordinary value 100 |
| Attack speed | Base 0.65 with pct 0.54, effective **1.001**; current packed mod `[650,1001]` |
| Range | 25; attack-distance modifier inactive. `ai_distance` is 77.5, a selection/search value, not melee hit range |
| Animations | `attack1`, followed by `random_anim=('attack2','attack3')`; source cycles these with `atk_index`, rather than random selection |
| Projectile | None for 100101. SpellHit applies damage directly at the animation callback |
| Real damage entry | `common_close_atk.SpellHit -> Action_DealDamage -> DealDamage -> DoModifyHealth` |
| Secondary swing | When the primary is not a building, source also selects an excluding-primary 180-degree fan and deals NORMAL_RANGE damage to other targets |
| Special states | 100102 is a distinct enhanced leap attack; 100103 is another switch variant. Do not treat the switch chain as the normal combo's animation cycle |

**Bound the secondary swing by the fixture, not by rewriting the attack:** place it
where there are no other eligible units in the search/swing area. Validate that the
runtime catalog supports that isolation. No arbitrary second victim is damaged; an
unexpected eligible second target is an unsupported fixture state, not permission to
silently suppress real splash or add a general AoE engine.

`meiguoduizhang_passive.py` (`6702b516`) subscribes to shield-go/back events, which
activate movement/shield/special-attack effects. An untouched, unswitched 100101 with
no shield skill used does not require executing those inactive effects. The live
observer must verify the actual current atk1 and absence of relevant active modifiers.
4039's omitted passive 204303 is `soldier_enhance`: it depends on lane/tower/level
differences and its damage-reduction callback does not reduce hero-origin damage in
the inspected branch. Keep this a bare stationary fixture, not a complete lane soldier.

Source: `e4d49ebc` row 1001; `717495e3:12-20,264-275` and row 100151;
`f3484e0b:705-758,1211-1244`; `977033b8:440-563`; `7640e35a`; `2dcd8c81`.
This physical path is separate from 7F-1's controlled DIRECT_DAMAGE **7** and subtype
ADDITION **5**. Do not invoke the type-7 API and merely relabel its packets physical.

## 6. Damage-formula decision: include the exact narrow branch

**Choose option A.** No guessed or client-supplied damage is required. At the supported
initial state, the first ordinary hit is **100 physical damage**, yielding **1126 HP**.
The value happens to equal the old proof's input; its derivation is different.

Trace and preserve this source order (`0e910edd:8-88`, `977033b8:153-374,456-563`):

1. `CalcTotalBonus`: source 20 selects the attacker's calculated AD and multiplies by
   power 1. No base or target bonus here. Level-1 AD is 100, not a level-growth value
   added again. Hero `lv` growth applies on later level transitions, which are excluded.
   See `6832c884:1330-1355` construction and `775572af:75-100` level-up application.
2. Building conversion does not apply to 4039. No damage min/max keys are configured
   in this proto; base/special/all-damage/soldier ratios are 1. Attack/physical bonuses
   are 0, crit chance 0, callback additions/reductions absent.
3. Victim damage/attack/physical reduction multipliers are 1; attack block is 0.
   Source clamps damage to at least 1 before resistance.
4. Armor is 0 at minion level 0. With no penetration, `pene_phy=0`,
   `pene_phy_percent=1`, `pene_extra_phy_percent=0`. Effective nonnegative armor is
   `max(0,(armor-flat_pen)*remaining_percent)`. Reduction is `R/(500+R)` for R >= 0,
   `R/(500-R)` for R < 0. Here it is 0. Preserve the source
   `max(int(damage*(1-reduction)),1)` truncation/clamp.
5. Victim physical/all vulnerability are 0. Final modifiers are inactive; shield and
   inherent-shield maps are empty. Source converts final damage plus additions to int.
6. **Do not omit `DirectKill`.** For hero damage to SOLDIER_CLOSE, if the victim's
   *pre-hit* health is strictly below `0.2*max_health`, or below `direct_kill_damage`,
   source replaces the calculated damage with its current health. This is an execution
   rule, not `max(100, remaining_hp)`. At 226 HP the next attack deals **226**, reaching
   exact zero. The no-wave unit system initializes `direct_kill_damage=0`; lane spawn
   later changes it, but that spawn path is not active for this fixture.
7. Vamp and later reducers remain inactive. Require normal non-WTF cooldown state.
   PHYSIC immunity, INVINCIBLE/IMMUNE_DAMAGE,
   attacker ATK_MISS, damage/health/fatal/death callbacks and the existing HP floor/
   make-death guards must be handled or explicitly rejected if unsupported.

For this supported state the independently derived repeated-hit sequence is:

```text
1226 -> 1126 -> 1026 -> 926 -> 826 -> 726 -> 626 -> 526 -> 426 -> 326 -> 226 -> 0
           ten 100-point hits, then a 226-point source execution hit
```

The final execution threshold is **245.2**, with a strict `<` comparison. Do not lower
the fixture HP, weaken a threshold or use an analysis finisher to get a death.
The source's additional normal-attack magic damage only fits buildings and super/tank
soldiers, so it does not apply to this ordinary close soldier.

No general equipment, crit RNG, penetration system, shields, buff dispatcher, talent
engine, negative-armor support or level scaling is required in production for the
fixed zero-modifier branch. Document and validate that branch. Independent tests
derive inactive defaults from ATTR_DICT/ModComponent and data, not the implementation.
Unexpected active effects must fail closed before HP or cast-side rewards mutate.

Reuse 7F-1's HP mutation, batching, death and reward mechanisms below a distinct
physical calculation entry. A small shared internal HP application helper is justified
by the concrete second caller. Preserve the existing direct API's guards and packets.
Physical hits use type **1**, `is_crit=False`, **`hit_flash=True`**,
`touch_shield=False`, `show_text=True`, unlike the earlier type-7 flag set.

## 7. Attack timing and original-client animation

**CONFIRMED:** AnimSkDataProto row **1100101** supplies the authoritative event data:

| Animation | Hit (animation ms) | Break / POST_CAST | End | Turn-related events |
|---|---:|---:|---:|---|
| attack1 | 201 | 300 | 1000 | pturn 250, turn 270 |
| attack2 | 202 | 301 | 1000 | pturn 251 |
| attack3 | 195 | 300 | 1000 | pturn 200 |

`ProcNormalAttack` resets to attack1 after a gap exceeding COMBOT_INTERVAL **3000 ms**;
otherwise `atk_index` cycles 0/1/2. Include all three small timing rows, since normal
repeat attacks use them. No projectile travel, native hit callback or hit RPC is involved.

`CalcSpellAnimRate` defaults to anim_speed_type 2. With effective attack speed 1.001:

```text
nominal interval = NORMAL_ATK_LEN / min(atk_speed, MAX_ATK_SPEED)
                 = 1000 / 1.001 = approximately 999.001 ms
source cooldown = int(nominal interval) = 999 ms
animation rate = end_event_time / (nominal interval + 100)
               = approximately 0.9099172802472503
183 param[4] = int(rate * 100) = 90; receiver uses 0.90
```

Do not round server animation rate to its two-decimal wire representation before
scheduling damage. Source server animation time advances by the actual movement-time
delta times the full rate, casts the accumulated animation time to int each update,
and triggers when `previous < event_time <= current`. It even advances by one when
integer conversion leaves time unchanged. `_to_add_set` is merged at the next animation
update; commands precede animation processing in the source frame. These details
matter at event boundaries.

The useful analytical windup is about 221 ms for attack1, but **not a hard-coded
221 ms timer or a universal four-frame assertion**. Use the existing frame-loop delta
sequence and an independent source-rule oracle for crossing. Pin the distinction
between command acceptance, animation start, hit processing, flush and send time.
The replacement's 15 Hz scheduler is an accepted development reconstruction;
original external scheduler frequency and tie ordering remain UNKNOWN. On stalls,
define event processing against actual simulated/movement clock advancement and test
that one hit crosses once; do not retroactively replay unbounded missed attacks.

The original online input sender sends the request, not a complete predicted attack
animation. Server **85** establishes spell/target/resource state, **183** starts the
model animation and advertises cooldown, **84** ends it. The source sends 85 before
Action_PlayMainAnimation changes animation rate; 183 carries the actual rate. Sending
an approximate animation-only packet or assuming UI button feedback is the hero swing
is insufficient. No broad animation-state interpreter is required.

Source: `88bd78fe` row 1100101; `a5e7d797:479-540,695-705`;
`f3484e0b:637-679`; `e650c5e3:30-99,304-343`; `fb4e547b:137-158,266-335`;
`2a30e8a2:26-32,95-109,153-179`; `95dbd484:30-64`; `3381d92a:61-105`.

## 8. Target, range, visibility and chase decision

**CONFIRMED source range, no native dependency:**

```text
d = max(0, hypot(attacker.x-target.x, attacker.z-target.z) - target.model_radius)
4039 model_radius = 2.5
command accepted in place: d < 25          (center distance < 27.5)
SpellHit permits:          d <= 2 * 25     (center distance <= 52.5)
```

The mapper helper's argument `need_both_radius=False` subtracts **only the target's
model radius**, not both collision radii. The command's preliminary `distance+5`
tolerance is followed by the strict `<25` test for a hero versus nonhero and does
not extend this branch to 30. At hit, `>50` returns; equality is allowed. Range is
checked twice with different bounds. No guessed edge-distance rule is acceptable.

**Defer chase/auto-approach.** Place the fixture about 20-24 center units from a
stopped hero, safely inside the command bound and away from all other eligible units,
grass, fountains and tower effects. Reject out-of-range commands without moving,
starting a spell or scheduling damage. This is an explicit supported boundary;
the source normally `MoveToUnit`s and retries via `_ChaseCallback` out of range.

Source selection requires hostile faction, live state and nonzero max HP, permitted
unit type, no CANNOT_BE_SELECTED, relevant ATTACK_SELECT/SPECIAL_ATTACK_SELECT or
SPELL_SELECT immunity, and compatible different-space state. The command system's
generic `_CheckCanAcceptSpell` also checks SPELL_SELECT before its normal selection
filter, so preserve both checks where relevant. A soldier is not excluded by 100101's
`select={'faction':1}`. Unit `no_select`, model visibility and forced-sync state also
matter to client/native candidate production; validate them rather than patching them.

UI `SelectOneTarget` uses sight and native mapper aggregation. `FilterSelectTarget`
at explicit command processing defaults `is_sight=False`; auto-repeat uses
`ignore_in_grass=True`. These are different checks. In this phase the sole supported
target must remain in declared clear, visible space. Unsupported hidden/grass states
fail closed; this is a conservative bound, not a claim to full native fog behavior.
No additional explicit ray/line-of-sight test appears in the inspected Python melee
command/hit path. Native sight/aggregation occlusion rules remain UNKNOWN.

**Natural selection assessment: INFERRED feasible.** Ordinary 245 initializes the
original unit/spell state and registers the visible model/unit. The 7F-1 live proof
already confirms the model and mapper entry. BattleAIProto selection modes include
SOLDIER 4; mode 7 explicitly prioritizes minions. The regular attack control with one
isolated visible enemy is the preferred proof. No evidence says lane AI or a waypoint
is required to select this soldier. Confirm the UI's chosen GUID and original 489
before claiming organic support. 516 may accompany accurate/lock selection but does
not replace the 489 attack.

If the client does not select it, inspect its real unit registration, no-select/
immunity flags, visibility and existing battle-setting mode. Fix only a demonstrated
source-backed constructor/replication omission. Do not inject an attack, edit client
target filters, patch UI, or broaden into fog just to manufacture a green proof.

Source: `7d81771c:68-87`, `6618fc92:358-429,532-557`,
`8abb5d16:223-261,395-413,555-673`, `ac644ef9:243-272`, `5939589f` rows 1/3/5/7,
`61300108:303-334`, `01913d0a:213-296`, `33fe9af6:109-234`.
The radius-input **3** versus observed native **4** discrepancy is unrelated to this
Python **model_radius 2.5** calculation. No radius/crowding parity claim is added.

## 9. Retained hero/runtime readiness and production scope

| Responsibility | Current state | Proposed narrow change |
|---|---|---|
| Identity/faction/level | Present in StaticWorld/HeroState, protected by 7F-1 context identities | Reuse, additionally bind network intent to this session's controlled hero |
| Attack/speed/max HP/mana | Source-backed startup templates replicated; mutable server HeroState lacks attack/cast/resource authority | Initialize the exact supported attack stats and the current HP/mana/resource values needed for 85; never send 85 zeros that overwrite the hero |
| atk1/spells | Original client has spells from 245; server holds only provenance metadata | One configured current slot 100101, current cast GUID, animation index and supported inactive state |
| Target/command | Movement input is decoded; attacks currently return `unsupported_action` | Decode actual 489/297 and optional 516, keep one authoritative target/intent per owner |
| Clock/movement | Existing 15 Hz frames and authoritative TCP movement | Add source-order command/animation gates before damage flush; block windup movement and restore normal steering correctly |
| Damage/death/reward | Match-owned CombatDamage already implements HP queues and payout | Narrow physical entry plus common HP application, NB-1 preservation, correct type/flags |
| Journals/paired ownership | Shared combat object and independent cursors already exist | Share attack state and advance once; faction-scope vision notifications; cancel departing owner's intent |
| GUIDs | Shared non-reusing RuntimeGuids | Use it also for cast/vision identities; do not reuse target, cure or cast GUIDs |

Likely files, **not edits made in this pass**:

- `movement.py` / a small input helper: route 489 once, preserve old validation, expose
  steering intent to attack gates; parse 297/516 without allowing foreign ownership.
- One concrete `basic_attack.py` module and minimal derived data: fixed supported
  stats, target/command state, cooldown, three animation event rows and one physical
  formula adapter. No generic spell runtime.
- `combat_damage.py`: shared HP application with physical provenance/guards, NB-1
  non-destructive drain and diagnostic event results. Keep controlled type 7 separate.
- `gameplay_start.py`: command, movement, animation, damage/flush/death order and delivery
  after locks; `static_world.py`: state initialization; `paired_match.py`: match-owned
  attack progression and per-owner disconnect cleanup. Preserve lock ordering.
- `runtime_guids.py`: reuse allocation API; its implementation likely needs no change.
  `sync.py`: existing authoritative rewards should remain sufficient, with regression
  coverage. Change it only for a demonstrated integration need.

The isolated fixture can still be opted in through an analysis driver. That driver
may place/observe the target and coordinate evidence; it must not schedule any of the
core proof's attack or damage events. No ordinary lane spawn is implied.

## 10. NB-1 hardening decision

**Required inside 7F-2, before enabling organic damage.** The preferred new attack
path enqueues intent and executes hits inside the same locked `advance` ordering as
damage flush and death drain. Network receipt must not apply damage directly.
That reduces the currently known race, but leaves the public direct API and future
shared physical HP entry vulnerable unless the drain also stops losing candidates.
This small hardening is justified by the concrete new damage caller.

**CONFIRMED current defect:** `_drain_deaths` swaps out the queue, then `_reward_state`
can raise. A directly applied lethal followed by a nearby ally entering reward range
leaves HP <= 0 without death, drops the candidate and lets the exception escape. The
supported 7F-1 scheduler cannot reach that interleaving; do not relabel it a demonstrated
7F-1 gameplay failure.

**Recommend:** make drain validation non-destructive. Re-evaluate reward eligibility
at death time, as source does; on unsupported state retain the candidate and all
unprocessed candidates, record an explicit blocked/rejected drain result, and perform
no partial payout/death/release. Retry only against a later valid state, with normal
dead/identity guards preventing duplicate settlement. Teardown may discard state.
Do not snapshot rewards at enqueue time or silently pay one hero when a second is
eligible. Repeated unsupported frames must not multiply queue entries or diagnostics
without bound. Existing valid same-frame multiple-lethal semantics remain unchanged.

| Alternative | Assessment |
|---|---|
| Validate only before enqueue | Already done before HP apply; insufficient if state changes before drain |
| Scheduler-only public API | Useful ownership constraint, but an API restriction alone hides rather than repairs the destructive drain |
| Ignore/reject and discard at drain | Leaves the exact orphaned lethal that NB-1 identifies |
| Retain failed/unprocessed work atomically | Chosen, preserves source kill-time reward evaluation and fail-closed unsupported branches |
| General multi-recipient reward support | Unnecessary scope expansion |

Test retained candidates, later valid retry, repeated invalid drain, teardown and
multiple candidates. The supported live run still requires one reward recipient.

## 11. Candidate comparison

These are **INFERRED effort/risk assessments**, not schedules.

| Candidate | Source complexity and production prerequisites | Protocol work | Runtime/state work | Live observability and tests | Scope risk / verdict |
|---|---|---|---|---|---|
| A: organic melee + narrow physical formula | Medium; command/event path is clear, 100 AD versus 0 armor is tractable; include execution threshold and NB-1 | 489/297, optional 516; 85/183/84, facing/stop and normal damage flags | One supported caster/target, recovery/CD/repeat, shared scheduler and physical adapter | Strong: real button -> timed swing -> HP loss -> one kill/reward; meaningful negative and timing tests | Bounded if no chase/buffs/extra victims. **Choose** |
| B: command/timing + controlled amount | Nearly the same input/state/presentation work as A | Essentially A's packets; type 7 would misrepresent this spell | Same cast scheduler, plus an artificial damage boundary | Observable swing/HP loss but weaker formula claim | No justified source caller for replacing 100101's physical path with type 7. Reject here |
| C: input plumbing only | Lower formula work, but command ownership/decoding/targeting still required | Real 489, optionally lock/cancel; no hit response | Intent queue and ownership only | Proves command reception, no combat | Too small given resolved timing/formula. Use only if a newly observed prerequisite forces rescoping |
| D: server-authored attack first | Avoids organic input temporarily but not cast/formula work | S->C cast sequence; packet shape separately evidenced | Same controller with injected intent | Mechanism proof, cannot claim organic initiation | No concrete client input blocker found. Reject |

## 12. Protocol/notification scope

Use the existing gate-7 request and gate-8 notification envelopes. No new public RPC.
Keep numeric GUIDs versus extension references exactly as the source sender expects.

| Notification | Minimum supported contract |
|---|---|
| C->S 489 | Real BTN_SPELL/atk1/target data, owned hero, inactive unsupported actions explicit |
| C->S 297 | Owned hero ref only; stop repeat state, leave current cast's source behavior intact |
| C->S 516 if sent | Owned hero ref + target ref/None; lock metadata only |
| S->C 16 NotifyFacingTarget | Hero ref, position components `int(coord*10)`, source param map including target ref; no forced turning wait |
| S->C 1 NotifyStopNormalMove | Hero ref + current x/z, when source stop changes movement state; coordinate with authoritative replication |
| S->C 85 NotifySpellStart | Hero ref, unique cast GUID, 100101, initial normal CD 0, HP/mana/resource times 100, param active/target and optional slot/rate, orientation |
| S->C 183 NotifyPlaySpellImpl | Hero ref, same cast GUID, 100101, source cooldown 999, compact integer-key params: default attack1 or key 1 attack2/3, key 4 rate 90 |
| S->C 84 NotifySpellEnd | Hero ref, same cast GUID, NORMAL status, actual break type, orientation, nonparallel type; no stale spell in client |
| S->C 58 NotifyCombineCreateFxTypeHit | Ordinary batched hit tuples `(caster_guid,target_guid,100101,hit_sfx_index)`; index follows atk_index/fallback in SpellHit |
| S->C 238 NotifyVisionBlown | Hero ref, victim faction, fresh sight GUID, 2000 ms, faction-scoped; see limit below |
| 252 / 253 | Existing batching/exact-zero semantics, **physical 1** and real physical flags; first hit health 1126 |
| 258 / 248 / later 249 / 235 | Existing correct reward, release, deferred deletion and persistent gold/EXP behavior |

85 `param[1]=True`, `param[5]=target_guid`; slot defaults to atk1. 183's defaults
and optional keys must come from `_UnitPlayAnim`, not copied from a different hero.
`NotifySpellEnd` clears cast status on the client. 263 `NotifyUnitAnimRate` is only
needed if the selected source rate-change branch occurs; it does not occur at the
retained effective speed/1000-ms animation case. 118 is not required on every death
if ordinary client target invalidation/297 already does the job. Do not add packets
merely because they sound useful.

7F-1 deliberately used `expose_vision=False` and no FX. **Do not silently carry those
inputs into the real attack.** Default hit FX batching is a small existing receiver,
not an asset implementation. `visionBlown` sends to victim faction, which has no human
recipient in the one-client proof. Preserve that event/provenance and recipient
semantics; do not broadcast it to faction 1 to make it visible. A full server sight
model remains outside this already-visible fixture. If later two opposing clients
need the server-side sight effect, that broader claim must be scoped separately.

Source: `4734ca0b:22-222`, `3381d92a:61-105`, `32acf5e0:271-277,340-379`,
`ba7dd511:9-19,385-406`, `38a00685:51-104`, `85855f98:157+`,
`5a3f929c:169-182`, `54516bec:8-24`, plus the inherited 7F-1 packet contract.

The current journal delivers combat events to all cursors. Vision needs its actual
faction recipients even though other cast/damage events use source NotifyAll. Keep
this narrow and preserve delayed-cursor behavior; do not open a general AOI redesign.

## 13. Explicit exclusions and carried gates

Exclude arbitrary hero support; enhanced/shieldless/switch attacks; offensive skills;
projectiles; chase/auto-approach; pathfinding and target-bound movement; multiple
damage victims/cleave execution; lane spawns, waves and AI; equipment/talents/active
buffs/debuffs; crit, shields, penetration and general modifier engines; hero death,
respawn, tower combat, objectives, match ending/results; full fog/LOS; native moving
minion crowding/push-out and collision-grid mutation. No SQL/schema/profile changes.

**Old gates, not new blockers:** N1, F2, F4, UDP/KCP loss/reorder; reconnect/state
rebuild; external SendGameLoaded/results/game-over/hall return; D1/D2/D3, door-68
OBB and fresh per-match dynamic registry before collision mutation; full AOI and
concurrent production matches. Keep passive salary absent under the existing bounded
economy. Gold correctness remains start gold plus this kill reward.

**7F-1 precision carry-forward:** game-over damage no-op remains a bounded simplification;
source only suppresses KillUnit during game-over. Int EXP 52 was accepted although
source yields float 52.0; newbie ratio 1.0 remains inferred. Native radius input 3
versus observed 4 remains UNKNOWN. The creation offset occurred only in attempt 2;
attempt 3 matched position. None is promoted to dedicated-server parity.

**New implementation obligations:** authentic input reception/selection, missing cast
authority, physical type/flags/formula, source timing, movement gating, repeat/297,
safe drain and recipient filtering for the vision event. These must be resolved
inside 7F-2 before its bounded completion claim.

## 14. Focused implementation testing plan

Keep every accepted 7F-1 test and inherited pin unchanged. Pin the existing 44 new
7F-1 tests as inherited when creating the next runner. New expected values must be
derived from the recovered tables/functions and independently checked, never copied
from a runtime snapshot or calculated by the helper being tested.

1. Decode real-sender-shaped 489 `[ref11,3,[1,target],False,None,True,None,489]`,
   bytes/string slot mapping as applicable, optional supported metadata, malformed
   flags/data/GUIDs, null-unit resend, foreign/detached hero and cross-match references.
   Cover real 297 and 516, not merely a new internal command object.
2. Validate enemy/alive/registered/selectable target; reject friendly, dead, missing,
   stale, unsupported type/hero/spell/switch, disabled attacker, immunity, other-space
   and supported-layer violations. No protocol disconnect for a well-formed but
   unsupported gameplay branch; no hidden damage from rejected requests.
3. Range boundaries from independently read 25/2.5: start `<27.5` center distance,
   hit `<=52.5`. Check both equality cases, just inside/outside, no chase/movement
   start on rejection, no substitution of collision radius 3 or 4 or hero radius.
4. Source animation rows 201/202/195, break 300/301/300, end 1000; 3-second combo
   reset, actual index cycle, attack speed 1.001, cooldown 999, full server rate and
   wire rate 90. Check the per-update integer crossing rule with real frame deltas,
   first frame/order, a large delta/stall and repeated/lagging advance calls.
5. No HP loss before the hit; exactly one hit after crossing; stale cast callbacks
   cannot hit a new target. Dead/deregistered target during windup, target moving
   outside start range but inside hit allowance, then beyond hit allowance. Do not
   assert an extra hit-time visibility/faction query as source behavior if absent.
6. Correct movement semantics: normal windup blocks ordinary movement; 297 ends
   repeats but permits the valid current hit; POST_CAST movement can break; early
   rocker 170-ms behavior, release, repeated keys, subsequent normal steering.
   No accepted static-collision/movement tolerance is weakened.
7. Repeated commands cannot accelerate cooldown or create parallel casts. Correct
   auto-repeat without new same-target packets; same-priority MAIN_CAST replacement,
   POST_CAST replacement, pending-target identity, death stop and subsequent 297.
8. Physical branch derives first damage 100/HP1126, type1/hit_flash true. Cover source
   truncations/clamps, zero/default modifiers, physical immunity and unsupported
   modifiers/callbacks before mutation. No type-7 call hidden under physical labels.
9. Execution rule strict threshold, pre-hit state and no-wave cutoff 0. Independent
   full repeated sequence ends with damage226, not100. Verify 10 regular hits plus
   one execute, one 253/death/reward/deletion, stale/post-death inputs inert.
10. Exact 85/183/84 references, cast GUID and compact params; hero resources preserved,
    correct facing/stop, hit FX indexes, victim-faction-only vision. Unit/cure/cast/
    sight GUID interleaving is unique; no hard-coded next target GUID.
11. Physical provenance retains real owner/caster, actual spell/cast/hit event and
    target. Same-frame controlled and physical events preserve signed HP and source
    flush/death ordering. No duplicate 258/248/249 or reward rollback in later 235.
12. NB-1: direct lethal, move ally into reward radius before drain, observe retained
    candidate/no partial payout/no exception escaping the frame; repeated invalid
    drain bounded; restore valid state and settle exactly once; preserve subsequent
    queue items; final teardown clears pending work.
13. Registered paired-peer ownership, actual concurrent advances, delayed/diverged
    cursors, faction recipients, sends after shared/combat locks released. A peer
    cannot initiate the other's attack. Disconnect cancels its repeat/callbacks while
    survivor lifecycle/reward state persists; final disconnect clears everything.
14. Full 7F-1, 7E-1 lifecycle, static-grid/movement and historical regressions. Preserve
    the sole intentional N1 expected failure and accepted evidence bytes.

Use the new phase runner once created and `.venv\Scripts\python.exe`. Before then,
only `analysis/phase7f1-direct-damage/run_tests.py <label>` is the current full runner.
Start retained PostgreSQL normally, never reset, and restore its initial running state.
Report exact totals and all separate native/live tiers not rerun.

## 15. Minimum original-client proof plan

One retained original client is enough. Use fresh reversible backup/observer staging
and the established account proof watcher; preserve the guest. Do not alter original
attack UI or constructor targetability to manufacture the input.

1. After intro protection/layer transitions, move the human into clear isolated space
   and stop. Create one ordinary enemy 4039 at a safely in-range source-valid position.
   Record actual GUID, server/client position, faction, layer, HP1226, model_radius2.5,
   current hero1001/atk1=100101, AD100, attack speed1.001 and inactive modifiers.
2. Human presses the original attack control. Observe natural selection of that exact
   target and the original gate7/opcode489/action3/slot1 request. A read-only observer
   may log input, selection and state; it may not invoke SendAttackCmd or submit damage.
3. Correlate authoritative acceptance and range validation with 16/1 as applicable,
   85/183 and the visible hero swing. Record cast GUID, source animation, event progress
   and frame clocks. HP stays1226 before hit, then becomes1126 with a visible bar change
   at the source-derived hit event. Preserve source notification order and flags.
4. Demonstrate repeats follow cooldown and the three animation rows even if the
   client suppresses redundant packets. Demonstrate a real movement/297 stop and
   resume without an early/duplicate hit. Record legitimate pending-hit behavior.
5. Continue ordinary attacks on the same fixture through the predicted source
   execution hit: one death, +38 gold/+52 EXP, 258/248 and later249. Observe at least
   two subsequent235s retaining338 gold/52 EXP. No analysis damage/finisher events.
6. Check no receiver traceback, malformed packet, unresolved ref or observer error;
   healthy movement/clock and existing 7E lifecycle; unchanged accepted static masks.
   Preserve reward/isolation assumptions throughout. One client, not two, is required.
7. Restore documents, configs and package bytes identically; record hashes, unchanged
   retained guest/DB data, generated staging cleanup and restored process/DB state.
   Keep raw captures/screenshots/identifiers private and run the phase secret audit.

A nonlethal first hit is the **first checkpoint**, not the preferred completion gate.
Once source-repeat and the execution rule are implemented, lethal proof reuses the
same path without a new subsystem. If selection/animation fails, report that specific
failure and rescope openly; a server-injected cast is only a mechanism diagnostic and
does not satisfy the organic milestone.

## 16. Source/data pins for implementation and remaining UNKNOWNs

[source_hashes.json](source_hashes.json) is the exact inspected dependency inventory;
use its full virtual paths/hashes rather than pinning all recovered spells. Inherit
the accepted 7F-1 source/data/test manifests without rewriting them.

| Purpose | Specific sources to pin/use |
|---|---|
| Original attack control, selection/send and slot mapping | `cef81819`, `33fe9af6`, `f4e6c5de`, `5939589f`, `d52f40e4`, `9a11f3f6` |
| Input receivers and real command/repeat/cancel handling | `85d433af`, `6618fc92`, `11aca73e`, `01913d0a`; existing notify encoding/manager `5c357121`, `85a212ac` |
| Actual configured attack and supported state | `e4d49ebc` row1001, `717495e3` row100101, `7640e35a`, `598332bf`, `f3484e0b`; passive exclusion evidence `6702b516`, `2dcd8c81` |
| Timing and rate | `88bd78fe` model1100101 only, `fb4e547b`, `2a30e8a2`, `95dbd484`, `a5e7d797`, `e650c5e3`, `cf552240` |
| Target/range, facing and movement cancellation | `8abb5d16`, `ac644ef9`, `7d81771c`, `32acf5e0`, `ba7dd511` |
| Physical formula, defaults and HP/death reuse | `0e910edd`, `977033b8`, `0fed64ac`, `84b05cb8`, `8f9ea8a0` row4039; inherited `6832c884` and accepted reward sources |
| Client spell/animation receivers | `4734ca0b`, `3381d92a`, `01913d0a`, `2268c82d` from inherited manifest |
| Hit FX/default vision | `38a00685`, `85855f98`, `5a3f929c`, `54516bec` |
| Data/animation lookup and scheduler ownership | `59227f1e`, `dbb66f70`, `49a0d5ef`, `61ccb70a`, `93d8a3c6` |

Pin the existing restricted readers as tooling dependencies. Extract only the selected
stats, defaults, proto fields, three animation rows and constants into the new bounded
runtime data. Do not copy recovered source/assets or all hero/buff/animation tables.
Keep corresponding baseline production and evidence hashes in the new phase's
prerequisites. This pass adds no production data file or implementation tool.

**UNKNOWNs / risk ranking:**

1. Natural selection of the source-created fixture and actual live packet/metadata
   variant. Source supports the path; the earlier direct-damage proof never pressed
   attack. First implementation live checkpoint must establish this honestly.
2. 85/183/84 resource/state and rate acceptance, client native animation/data overrides,
   and exact frame alignment. Read-only live logging must compare current anim/spell
   data with the pinned row; source tables alone cannot prove installed presentation.
3. Interaction of movement, post-cast replacement and repeat suppression. Losing 297
   handling or using the legacy command system can produce an apparently valid first
   hit but a broken loop. This is implementation work, not evidence for a larger phase.
4. Unsupported reward state after lethal damage and queued work across peer teardown.
   NB-1 and scheduler ownership are explicit acceptance requirements.
5. Original dedicated server, external scheduler details, native sight/aggregation
   edges, full fog/LOS and moving minion/crowding geometry remain UNKNOWN.

No new **native work** is needed to choose this boundary. Selection is exercised well
inside its native query bounds; hit timing and relevant range come from Python/data.
Do not use the interactive ARMv7 session. Only if a specific unresolved installed
behavior blocks implementation should a bounded, hash-gated ARM64 investigation be
proposed, using the accepted read-only headless program and exact image hash.

## 17. Implementation acceptance criteria

Bounded completion requires all of the following:

1. Original player input initiates this path and is captured as the genuine source
   489. No injected command, arbitrary damage RPC, analysis event or direct HP edit
   stands in for its core proof. Placement remains explicitly controlled.
2. Exactly the supported hero1001/level1/current100101 and one enemy4039/level0 are
   authoritative, identity/owner/target/guard checked. Out-of-range/chase and other
   heroes/skills/modifiers are rejected without broadening scope.
3. Source cast/facing/movement state and 85/183/84 are correct. Each hit occurs only
   once at its selected animation event under source rate/crossing rules. Repeats,
   cooldown, 297, post-cast movement and death-during-windup work as specified.
4. The independent physical derivation produces100 initially, physical wire flags,
   the strict low-health execution and the expected11-hit sequence. No type7 fallback
   is used. Default FX/vision decisions and their recipient limits are explicit.
5. Physical application reuses authoritative HP/flush/death/reward machinery. NB-1
   retains failed work without partial effects, lost deaths, frame exceptions or
   duplicate settlements. Lethal proof pays38/52 once and later235s preserve it.
6. Shared ownership, divergent/delayed cursors, real concurrent calls and per-peer
   disconnect are safe. Cast/vision/unit GUIDs are non-reusing and sends occur after
   locks. Final teardown clears pending work. No SQL or collision-mask mutation.
7. New source-contract/negative tests and the full next-phase runner pass with only
   intentional N1 expected failure. Accepted tests/evidence/tolerances stay unchanged;
   exact totals, pin checks and non-rerun evidence tiers are reported.
8. One-client evidence meets section15, byte-identical restoration and secret audit.
   Canonical docs then record only achieved behavior and limits, and independent
   review checks the claim. No dedicated-server parity or generalized combat claim.

## 18. Suggested independent-review focus and publication record

Derive expected results from pinned source before reading implementation assertions.
Review especially active `cmd_system` versus legacy classes; integer slot/GUID and
297/516 shapes; foreign-owner input; source-float animation time versus quantized
client rate; recovery versus cooldown; per-cast target identity; type1 versus type7;
the **DirectKill** threshold and11-hit count; inactive passive/modifier assumptions;
source secondary swing constrained by isolation; 85 resource rollback; faction-scoped
vision; NB-1 retained queue correctness; paired advancement/teardown; and actual
human input versus instrumentation. Check that tests use independent source values.

This pass produced this planning report, a focused source hash inventory and sanitized
evidence/publication checks. HANDOFF's committed-status/obsolete next-action text is
factually corrected. ROADMAP, ARCHITECTURE, server README, production code, tests and
accepted phase evidence are unchanged. No implementation, native/live run, test suite,
DB operation, commit or push was performed. See [secret_audit.json](secret_audit.json)
for the publication audit; raw inherited evidence remains ignored.
