# Checkpoint 3: runtime removable subtype — map cure 73 (collision-neutral)

All 29 unit tables were scanned:
- 35: no protos.
- 74: unit 4998, mapper-ignored, never registered.
- 68: only hero-skill summons (wrf 1121301 and yxy 1075403, OBB). These need the skill engine and are out of scope.
- 73: MapUnitProto 4999, radius 0.0, created 20 units behind each of the six tier-1 delay-show towers at 10/13 s, without damage.

4999 is the only authentic engine-driven AddBuilding → RemoveBuilding lifecycle in this mode. It was selected for tracing. It changes no collision. See runtime_subtype_selection.md.
