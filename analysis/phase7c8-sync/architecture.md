# Gameplay and synchronization architecture

Scope: recovered active Python plus normalized bytecode and four replacement-server
live attempts. Replacement measurements do not establish the original server's
native scheduler. source_evidence.json maps virtual filenames to exact active bytes.

## Startup and network boundaries

The hall allocation owns the player/session identity. Combat has an independent
socket and persistent zlib streams. Startup is synchronous after genuine487 and the
all-loaded transition. Historical actor/static-world/map startup completes before
one228. The client switches WAITING5/LOADING3 to PLAYING6/PLAYING4. Source next runs
388's sender PreNotify, emits388, calls injected SendGameLoaded(map_guid), sets its
start flag, and runs activity startup. No client acknowledgment gates that sequence.

No downstream implementation was found in recovered Python/normalized bytecode;
the only normalized literal hit is the known callsite. A targeted ARM64 library
literal search also found no SendGameLoaded binding name, which alone cannot rule
out encoded or unnamed native logic. It is not appropriate to give it a
made-up service hash or conclude from its name that it only logs telemetry. That is
the remaining strict discovery blocker. Replacement bookkeeping is explicitly local.

NotifyManager._RunInSender executes PreNotify before encoding. NotifyPlayers selects
recipients and calls the host's SendNotifyToPlayer; NotifyPosToAllList alone sets
use_udp=True on this path. The replacement sends its same gate8 payload over the
established reliable TCP stream. Exact production UDP/redundancy behavior is not
implemented. This preserves hall/combat stream independence.

## World versus movement

The world scheduler calls CoreGameUpdate/Frame with elapsed milliseconds. The source
default CombatGame.server_frame_type is15;15/30Hz are distinguished elsewhere.
Commands, AI, timers, map events, skills, buffs and damage run on server-owned state.
Player input can arrive between frames. A separate CoreGameMovementUpdate_Interpolation
steps human-controlled units and supplies wall-timed full snapshots. Its caller and
precise cadence are outside the recovered Python. The minimal replacement combines
these at15Hz rather than inventing a second proprietary scheduler.

235 is clock and gold synchronization. 12 is human position/orientation state.
801/802 is a separate ping/pong channel. The client smoothly interpolates/extrapolates
position snapshots and reconciles errors. No deterministic lockstep broadcast was
found in this input path. See frame_lifecycle.md and authority_model.md.

## Visibility reports

SightPluginCheck in visual_update sends804 NotifyClientUseSightPlugin after ten
observations of an enemy model visible outside native faction sight. Its original
unit_notify receiver increments open_sight_cheat_cnt and logs at50; it sends no reply.
Entry/sync/movement attempts captured these automatic reports. Historical all-visible
constructor masks are the likely cause, but that is an inference. They are not a
joystick command or a connection failure. Fog-of-war/AOI correctness remains deferred
and must precede any claim of a healthy competitive match.

## AI, minions, towers and objectives

CONFIRMED source architecture:

- `1c5f43ae: AISystem.UpdateFrame_AI` runs hero, soldier, monster and summon work.
  Hero AI updates goal/arbitration/utility systems; special work is gated at1000ms.
  Soldiers use an active deque, a server division interval5, and behavior tick age
  >300ms. Monster and summon common work has >60ms gates when active. The exact
  amount of work per real server callback depends on the missing host schedule.
- `037393b6: map_spawn_component.PlayComponent.Play_Update` calls
  _UpdateMapSpawnSoldierEvent. `419d053a: SpawnSoldierEvent.Init` reads spawn_diff
  seconds into milliseconds and initial spawn time plus combat intro. Installed
  5v5 events were audited in7C-7:44 events, first wave38s. They create units/events
  on the server; clients receive construction/movement/visual updates, not AI brains.
- `32acf5e0: MoveSystem.UpdateAIMovement4Server` calls native mapper.Update, reads
  positions and drains movement information. ProcessMovementInfo sends movement
  notifications. This differs from the human full12 stream.
- `1a331826: BuildingSystem.UpdateFrame_Buildings` selects attack targets, checks
  cooldown/silence, changes target/lock effects and drives tower attacks. InitTowersAttackOrder
  builds dependency/invulnerability relationships. Ownership is faction/map state.
- Monster/boss timers, spring triggers, resource/objective map components and spawn
  events are server systems. map visual counterparts are presentation. None runs
  broadly in this replacement. Boss UI one-shots remain historical startup state.

INFERRED/UNKNOWN: exact production budgets and scheduling phases, hidden mapper
obstacle resolution, AOI and multi-client transport policy. No AI account was created.

## Skills, buffs and damage

`f4e6c5de: InputVisual.SetInputAction` encodes skill-button intents using slot/spell
data and direction/position quantization. `85d433af: NotifySetInputAction.RunNotify`
decodes those and dispatches non-rocker actions to server cmd_system.AppendInputCommand.
`6618fc92: CommandSystem` converts/queues commands, validates acceptance, handles
charge/chase/cache logic and processes spells. Movement proof does not implement it.

`a5e7d797: SpellSystem.SimpleCheckSpellCaster/StartCastSpell/StartSpellCooldown`
checks death, current cast, spell/slot cooldown and buff permissions, mutates server
cooldown and status, runs the spell module/coroutines and broadcasts NotifySpellStart
with resource/health/cooldown data. Spell end/cooldown UI are separate notifications.
Bullets/effects originate from spell actions and are updated by their own systems;
native mapper/clogic participates in movement and collision.

`977033b8: DamageSystem` handles immunity/dodge/crit/formulas and health mutation.
UpdateFrame_Damage batches NotifyDamageList with resulting victim health values;
some paths send NotifyDamage directly. `6832c884: UpdateFrame_CheckUnitDeath/KillUnit`
processes the death queue and NotifyUnitDie. Rebirth is timer/frame-driven through
RegisterUnitReborn/RebornUnit and NotifyUnitReborn. Server buff_system manages buff
state, effects and timers, with dedicated add/delete notifications. Intro and
faction buffs remain deferred; no arbitrary damage formulas were added.

Minimum movement can be isolated because the observed human is alive, unbuffed for
movement purposes, has zero turn delta and uses normal rocker input. Enabling skills,
AI, tower attacks, spawn timers or buffs would introduce additional validation,
notification and collision requirements. They must not be switched on just because
the current frames/ticks progress.

## Implementation boundaries

gameplay_start.py owns one-shots/session orchestration; frame_loop.py owns cadence;
sync.py owns235/801/802; movement.py owns the single human's intent/free-space state.
gateway.py only handles lifecycle, dispatch and sending. All state is in memory.
There is no SQL persistence for ticks, input, positions, AI, gold or combat.

The observer reads client state and wraps existing notification handlers. It does
not assign movement, trigger gameplay actions or change native code. Joystick input
was generated through original Android touch controls, not fabricated wire packets.
