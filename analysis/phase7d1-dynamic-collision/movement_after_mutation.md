# Movement after mutation

Building 27 is unit 4054, `BUILDING_BASE` (sub_type 61), the faction-1 base, at
(-384.4,-384.4), radius 32, model_radius 30. Its dev-controlled removal is a mechanism
proof; ordinary gameplay is not proven to remove this footprint.
Its native cell footprint extends east to x=-344. For each phase the original tile
packet places the player west of it. Genuine original joystick movement then runs
with no scripted position advance. Positioning packets are excluded from traversal.

The present/restored movement slides around the obstacle's north-west edge and
never enters an original blocked cell. Removed movement traverses original blocked
cells and stops beyond the complete footprint on original clear terrain. The server
registry and native IsObstacle2 queries agree true/false/true. Native acknowledgements
fail the run on an unexpected state, including the Python2 Unicode-key restore bug
found and fixed in rejected one03.

| Accepted run/player | Present residual | Removed residual | Restored residual |
|---|---:|---:|---:|
| one05 human11 | 0.054688 | 0.034729 | 0.054688 |
| pair08 human11 | 0.054688 | 0.034760 | 0.096930 |
| pair08 human12 | 0.066639 | 0.085358 | 0.066639 |

Values are Euclidean server-to-native stopped differences in world units.
Rendered own positions also agree: maximum0.096930; restored human12 rendered
residual0.046709. Original full12 coordinates are quantized to tenths and model
interpolation can differ by sampling phase. The exact native differential remains
tolerance0. Live acceptance requires stopped direction=None and residual<1, plus
native state agreement and full-footprint crossing, rather than accepting any small
residual as proof of removal.

One05: 219 genuine inputs, 95 position12 packets, 43 clock235 packets, 373 pongs,
pong-age p95135 ms/max138 ms. Pair08: 246/222 owned inputs, 200/189 received12,
55/48 clock235 and 474/391 pongs. Pong ages p95107/136 ms, maxima136/167 ms.
Every sampled receiver entry completed with zero runtime tracebacks/control errors.

No repeated snap-back was observed. This is a bounded conclusion from original
movement progress, correct native obstacle states, peer models and stopped samples.
It is not an exhaustive per-render-frame force-reset count or a WAN/stress claim.
Early development relocation is explicit, not counted as ordinary movement parity.

Mid-run removal/restoration and trace reset are additionally covered by168 recorded
native movement cases/10,800 positions, both factions, speeds36/34.5/56.6 and eight
approach directions. These are 120 distinct native setups (present and restored are
natively identical). Only 24 are mid-run: building 27, layer 0, frames 20/45, each
with explicit InitUnitTrace. Mutation without an explicit trace reset is unproven.
Live mutation happened only while players were stopped, and the live restore check is
a single centre IsObstacle2 point. Replacement revisions clear a movement trace before
its next substep.
Restoration around a moving unit uses native blocked-start correction; no damage
engine is required to exercise the mapper.
