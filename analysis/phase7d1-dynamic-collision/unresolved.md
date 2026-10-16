# Remaining boundaries

- Original building destruction lifecycle is UNKNOWN. Recovered Python
  `unitReleaseForMapper` disables queries for every building but calls RemoveBuilding
  only for subtypes 68/35/74/73, none of the 42 catalogued placements. Tower/base
  footprints therefore appear to persist after release; native-only callers of the
  remove path are not yet cross-referenced. Do not assume tower death removes cells.
- Building 27 / unit 4054 is `BUILDING_BASE` (sub_type 61), the faction-1 base. The
  accepted dev remove/restore is a mechanism proof on a state ordinary play is not
  shown to produce.
- The dynamic registry is process-scoped. The analysis runner creates one per process
  and each accepted run served one match, so cross-match leakage is not exercised.
  Bind a fresh registry to each match before non-analysis/reusable server wiring.
- Mutation oracle: 168 recorded cases are 120 distinct native setups (48
  present/restored pairs identical). Mid-run coverage is 24 cases, building 27, layer
  0, frames 20/45, each with explicit InitUnitTrace. Mutation without an explicit
  trace reset, restore around a stopped unit and non-moving observers are unproven.
- N1 early-disconnect F1 boundary: if a peer disconnects before the 1 s or 7 s intro
  layer deadline, the survivor may not receive that peer unit's later layer
  transition. F1 is correct for peers that stay connected.
  `server/combat_gateway/tests/test_phase7d1_review.py` is an expected failure that
  demonstrates it. Fix before reconnect or explicit early-disconnect claims.
- The proof uses exact client ARM64 RUN_ENV_SERVER. Original dedicated-server
  behavior, automatic native global trace reset and server-only callbacks remain
  UNKNOWN. Explicit InitUnitTrace is part of the tested mutation boundary.
- Catalog supports 42 actual placements, unit radius2, factions1/2 and layers0/3.
  Arbitrary placement geometry, other radii, flight and OBB movement need new native
  extraction/differentials. All current startup shapes are circles.
- Live humans are allies in one bounded PvE Easy match on healthy local compressed
  TCP. Door/faction2 parity is native-proven, not a hostile two-faction live match.
- F2 remains: coordinator holds its lock during socket send. Resolve bounded
  backpressure and queue isolation before WAN/stress/more-than-two-client claims.
- F4 remains: simultaneous duplicate hero picks need atomic reservation before
  arbitrary matchmaking. Proof clients choose distinct heroes through original UI.
- Original opcode12 UDP/KCP redundancy and lost-stop semantics remain a gate before
  switching transport or claiming packet-loss/reorder/WAN parity.
- Startup all-visible allied replication is not authoritative enemy fog/AOI.
  Declared15Hz host scheduling and inferred fountain-edge/timer phase remain.
- SendGameLoaded external_callback_implemented=False remains explicit. Re-gate
  results/game-over, reconnect and hall lifecycle before depending on host effects.
- Stopped position agreement and bounded movement observations support the absence
  of repeated snap-back here. There is no exhaustive per-render-frame reset count,
  long-duration stress proof, general multi-match or reconnect proof.

No damage, HP, tower attacks, rewards, skills, minion movement, jungle, objectives,
death/respawn, game-over or results engine was added. The standard CLI retains its
static asset loader; the analysis dev runner explicitly opts into shared dynamic
assets. Development control files are not a proposed gameplay protocol.
