# Stage B production finding

2026-10-20. Source reconstruction and client ARM64 stand-in evidence. No original
dedicated-server parity claim. Acceptance is the approved owner addendum v2.

CONFIRMED: the production `AIMovement` replays all 11 preserved native cases with
zero differences in float32 x/y/z/orientation, presence, source-used WALK/STOP fields,
packed integers, record order and emission frame. There are 34 own-faction WALK/STOP
records. `movement-production-stage-b-2.json` records the unfiltered result. Full
native sight/faction/AOI replay is expressly not claimed by that comparison.

The mover runs on the existing match lock and 15 Hz clock before the human lanes.
It consumes global 33 ms substeps, mirrors the authoritative soldier and mapper
position, and queues continuation until the next Update. No second production timer
or scheduler was added. Death removes the mover with the existing mapper removal;
OVER refuses further commands and motion; teardown clears the component.

The explicit fixture entitlement follows recovered `AddUnitSightByFaction` /
`SetInSightFaction` and faction-scoped `NotifyUnitSight` 143. It requires the registered
live opposing human in the same match. The next movement phase emits AOI-enter before
its current WALK or STOP refresh. Subsequent records go to the unit's faction and
explicitly entitled observer factions. No neutral records or unconditional movement
broadcasts are emitted. This is an explicit entitlement, not native sight eligibility.
One observer entitlement persists for this fixture's lifetime; general leave/re-entry,
grid refresh, dead-observer policies and reconnect are deferred.

The component only accepts the registered, live, layer-0 4039 target. It validates
finite `{x,z}` points and static collision clearance before mutation, including the
direct segment selected after nearest-point trimming. It does not route around an
obstacle. Repeat commands while moving are idempotent; replacement and explicit stop
follow the preserved native cases.

Only two existing production files have successors: `combat_damage.py` initializes
and clears the component, and `match_runtime.py` integrates its phase and scoped
opcode-6 journal delivery. The component itself is a new file. Existing accepted
tests, golden bytes, historical seals, recovered sources and frozen scope remain
unchanged. Creation and path commands occur only in tests or the analysis driver.

The 12 new tests cover native replay, independently packed wire bytes, entry and
refresh order, independent faction-1 cursors, no enemy output without entitlement,
cross-match isolation, malformed/blocked refusals, repeat/stop, actual death,
OVER/teardown, mirrored authority, real attack-range use of the moving position and
blocked trimmed shortcuts. Original-client acceptance is a separate Stage C gate.

The source/native sight explanation and raw-versus-wire distinction remain in
`SIGHT_FINDINGS_2026-10-20.md`. Complete AOI/sight, full C8 near/far observer-stream
parity, general visibility, minion AI and waves are deferred by owner decision.
