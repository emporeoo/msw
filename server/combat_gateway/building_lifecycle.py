"""Source/native-backed building release contract; no damage or death engine.

UnitComponent.unitReleaseForMapper calls SetDisableQuery (a native no-op for
buildings) and zeroes sight, and calls RemoveBuilding only for 68/35/74/73. MAP_BOOM
74 is mapper-ignored at init, so its remove branch never runs. Native ARM64
constructs/destructs cells only when radius > 0, and pushes overlapping units out
on add only when radius >= 2. Other footprints persist until match teardown
(mapper.Terminate deleting the whole BuildingManager). See
analysis/phase7d2-removal-lifecycle/.
"""
from dataclasses import dataclass, replace
import math

BUILDING = 6
BUILDING_TOWER_1 = 631
MAP_BOOM = 74
REMOVE_ON_RELEASE = frozenset({68, 35, 74, 73})
MAPPER_IGNORED = frozenset({MAP_BOOM})
PUSH_OUT_RADIUS = 2.0
TOWER_CURE_UNIT = 4999
TOWER_CURE_BEHIND = 20
CURE_TOWERS = {23: 4063, 24: 4066, 30: 4069, 31: 4072, 37: 4051, 38: 4059}


@dataclass(frozen=True)
class ReleaseEffect:
    # Python call intent, never a mapper query-disabled building state.
    disable_query: bool
    sight_zero: bool
    remove_building: bool
    collision_cells_removed: bool
    collision_until_teardown: bool
    building_removed: bool | None = None


def release_effect(unit_type, sub_type, radius):
    """Source call intent and radius gates, before an actual removal is attempted."""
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
    """Report actual removal separately from source call intent and collision effect."""
    effect = release_effect(unit_type, sub_type, radius)
    removed = bool(world.remove(identity)) if effect.remove_building else False
    return replace(effect, building_removed=removed,
                   collision_cells_removed=removed and radius > 0)


def match_placements(buildings, placements):
    """Join by source identity and geometry, rejecting missing or ambiguous inputs."""
    def key(unit_id, faction, x, z, orientation):
        if not all(math.isfinite(v) for v in (x, z, orientation)):
            raise ValueError('nonfinite building placement')
        return unit_id, faction, float(x), float(z), float(orientation)

    by_key = {}
    for placement in placements:
        k = key(placement['unit_id'], placement['faction'], placement['pos'][0],
                placement['pos'][2], -placement.get('facing', 0) * math.pi / 180)
        if k in by_key:
            raise ValueError('ambiguous placement')
        by_key[k] = placement
    matched, identities = [], set()
    for building in buildings:
        m = building['mapper']
        k = key(building['unit_id'], m['faction'], m['x'], m['z'], m['o'])
        if m['id'] in identities or k not in by_key:
            raise ValueError('catalog does not match source placements')
        identities.add(m['id'])
        matched.append((building, by_key.pop(k)))
    if by_key:
        raise ValueError('unmatched source placements')
    return matched


def cure_position(mapper, hero_orientation=None):
    orientation = mapper['o']
    if not math.isfinite(orientation):
        raise ValueError('invalid tower orientation')
    if not orientation:
        if hero_orientation is None or not math.isfinite(hero_orientation):
            raise ValueError('zero tower orientation requires source hero orientation')
        orientation = hero_orientation
    return dict(tower_id=mapper['id'], faction=mapper['faction'], o=orientation, radius=0.0,
                x=mapper['x'] - math.cos(mapper['o']) * TOWER_CURE_BEHIND,
                z=mapper['z'] - math.sin(mapper['o']) * TOWER_CURE_BEHIND)


def tower_cure_positions(buildings, placements, hero_orientation=None):
    """Cure 4999 placement for each tier-1 tower with delay_show_time (building_system)."""
    cures = []
    for building, placement in match_placements(buildings, placements):
        identity = building['mapper']['id']
        if (building['sub_type'] == BUILDING_TOWER_1) != (identity in CURE_TOWERS):
            raise ValueError('cure tower subtype does not match accepted catalog')
        if identity in CURE_TOWERS and building['unit_id'] != CURE_TOWERS[identity]:
            raise ValueError('cure tower config does not match accepted catalog')
        if building['sub_type'] != BUILDING_TOWER_1 or not placement.get('delay_show_time'):
            continue
        cures.append(cure_position(building['mapper'], hero_orientation))
    return cures
