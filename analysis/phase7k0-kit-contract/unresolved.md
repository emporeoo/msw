# Open findings and owner-reserved decisions

All entries below remain open work. None reduces the accepted 91-kit/100-item Phase 7 coverage.

| Finding | Evidence / consequence |
|---|---|
| GB approval | CONTRACT and per-case JSON propose position/direction/speed bounds. Owner approval follows independent review, before production uses them. No event-frame slack is proposed. |
| Seven GM candidate groups | Exact ordered/large shape traversal; resource tracks/source bullet binding; terrain and Bezier building crash; full source force move; full source knock; general hero routing/AOI; full flying-layer routing/events. See the exception register for affected IDs. Missing reference branches are not an implemented GM fallback. |
| Source defaults and enum binding | force_move-default and missile-default are explicit source-binding-open matrix rows. Equal source/native enum integers are not a binding. The observed Action_* overrides must govern hand ports. |
| Large circles/fans | Domain extrema include static buildings and registered edge/out-of-grid units omitted by the current membership model. No small-query GX set result is generalized to these cases or to ordered ties. |
| Track 13 | Original track resource repeatedly loads. No independent host resource evaluator; no output lookup permitted. |
| Bezier 4/9 building tangent | Native hit frame 7 versus model 6. No 1-frame bound or tolerance tuning adopted. Unit tangencies separately reproduce. |
| Full force/knock semantics | Native authored expression and landing slices do not prove source speed/height/apex/control reduction, cancellation, animation or callback ordering. These must be ported and separately verified. |
| Path/crowding | Straight SetNoObstacle hero cases reproduce, including the fixed crowd. That does not certify native general route hierarchy, collision-aware crowds, moving-target repaths or observer AOI. |
| Trace tier T | Pilot is NO-GO for unconditional exact non-geometric sequences. Stable notification-name order is diagnostic only. No seeding, staged state or causal filter was authorized or added. |
| Unemitted input branches | Online spl1/spl2/spl4 were locked; action 4 unavailable; actions 5/7/8 not emitted. Source shapes remain unconfirmed wire behavior beyond the actual receipts. |
| Five missing AI rows | 1035, 1042, 1055, 1060, 1075 lack own AIHeroParamProto rows; runtime fallback remains for 7M. Null is retained, not invented data. |
| Measured-domain limits (review) | ±x bullet headings at speed 100, orientation-0 shapes, x-axis expressions. Rotated headings, fans and rectangles (with the `-u_dir.y` sign convention), other speeds and oriented collision footprints are unmeasured. |
| GB magnitude scaling (review) | Residuals equal one float32 ULP of the fixture's largest coordinate (126 to 350). One ULP at the map edge (about ±564) is 0.000061, above the absolute 0.000031 proposal. Owner chooses the bound form. |
| Non-penetrate force move (review) | 150/966 force rows use `_CalcNoPenetrateFMPos`, including 1001 spl2 (`target_pos_offset` 150) for 7K-1A. Unmeasured. |
| Track knock (review) | 18 knock rows (heroes 1003, 1006, 1086) use `TranslateByTrack`; same missing reader as bullet type 13. |
| C-PATH crowding (review) | Fixture defect: crowd units had `SetNoObstacle(True)`. Crowding is unmeasured; the case is no longer GX. |
| C-SHAPE remainder (review) | Exact-distance tie order (duplicate tower registrations tie systematically), rotation, server-only `AGGREGATE_IS_SIGHT`, off-grid registrations. |
| Native type 7 (review) | First-frame +v/10 term fitted at one speed; no cited ARM64 export. |
| Unit-trigger radius (review) | 10+5.5 observed, but owner and entering unit both have model radius 5.5. |
| Notification nested domains | All classes and types retained, with source/runtime evidence labels. Polymorphic payload contents and custom packers need source-guided handling per port; static reachability is conservative and not a proof that dynamic edges cannot add classes. |
| Local training exit | Current hall gateway rejects local LeaveCombatGame without an ended online match. Fresh restored session used. Production repair is outside this contract milestone. |

Historical carried gates in master scope v2 remain as scoped: N1, F2/F4, UDP/KCP, obstacle D1-D3,
five-client provisioning, disconnect policy and production coverage are not closed here.
