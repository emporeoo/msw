# Checkpoint 2: expanded oracle passed

438 cases / 26,640 native positions, exact error 0 with tolerance 0. Both factions,
speeds 36/34.5/56.6, constant headings, mid-run turns, release/re-press, blocked
starts and both intro transitions are included. The accepted 47/2670 oracle also
still has exact error 0. Counts and failures by class are in native_oracle_validation.json.

The initial comparison exposed 22 failures. ARM64 tracing resolved all of them:
short parent correction failure retains the clamped position for later movement
correction; a short intermediate waypoint consumes distance before removal; the
client runtime float trig polynomial differs from rounded double trig by one ulp.
No tolerance or fixture was weakened. Four focused precision regressions cover
these boundaries, including fail-closed movement if no walkable point exists.

Branch/path counts:

- correction_1000: 72
- correction_16: 30
- path_searches: 11998
- path_waypoints_1: 10896
- path_waypoints_2: 1096
- path_waypoints_3: 6
- stationary_substeps: 8509
- substeps: 67020

Native oracle remains the exact client in RUN_ENV_SERVER, not the unavailable
original dedicated server. Runtime libm was inspected as matching ARM64 local
evidence; its hash is retained with the private trace.
