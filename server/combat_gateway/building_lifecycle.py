"""Source/native-backed building release contract; no damage or death engine.

UnitComponent.unitReleaseForMapper always disables queries and zeroes sight for a
released building, and calls RemoveBuilding only for subtypes 68/35/74/73. MAP_BOOM
74 is mapper-ignored at init, so its remove branch never runs. Native ARM64
constructs/destructs cells only when radius > 0, and pushes overlapping units out
on add only when radius >= 2. Other footprints persist until match teardown
(mapper.Terminate deleting the whole BuildingManager). See
analysis/phase7d2-removal-lifecycle/.
"""
from dataclasses import dataclass
import math

BUILDING = 6
BUILDING_TOWER_1 = 631
MAP_BOOM = 74
REMOVE_ON_RELEASE = frozenset({68, 35, 74, 73})
MAPPER_IGNORED = frozenset({MAP_BOOM})
PUSH_OUT_RADIUS = 2.0
TOWER_CURE_UNIT = 4999
TOWER_CURE_BEHIND = 20


@dataclass(frozen=True)
class ReleaseEffect:
    disable_query: bool
    sight_zero: bool
    remove_building: bool
    collision_cells_removed: bool
    collision_until_teardown: bool


def release_effect(unit_type, sub_type, radius):
    """What original release does to the shared mapper for one registered building."""
    if sub_type in MAPPER_IGNORED:
        return ReleaseEffect(False, False, False, False, False)
    if unit_type != BUILDING:
        raise ValueError('only building release is modelled')
    if radius < 0 or not math.isfinite(radius):
        raise ValueError('invalid building radius')
    removes = sub_type in REMOVE_ON_RELEASE
    cells = radius > 0
    return ReleaseEffect(True, True, removes, removes and cells, cells and not removes)


def release(world, identity, unit_type, sub_type, radius):
    """Apply release to a dynamic world; only source-listed removable shapes mutate it."""
    effect = release_effect(unit_type, sub_type, radius)
    if effect.collision_cells_removed:
        world.remove(identity)
    return effect


def tower_cure_positions(buildings, placements):
    """Cure 4999 placement for each tier-1 tower with delay_show_time (building_system)."""
    cures = []
    for building, placement in zip(buildings, placements):
        if building['sub_type'] != BUILDING_TOWER_1 or not placement.get('delay_show_time'):
            continue
        m = building['mapper']
        cures.append(dict(tower_id=m['id'], faction=m['faction'], o=m['o'], radius=0.0,
                          x=m['x'] - math.cos(m['o']) * TOWER_CURE_BEHIND,
                          z=m['z'] - math.sin(m['o']) * TOWER_CURE_BEHIND))
    return cures
