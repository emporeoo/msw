"""Phase 7J-0: derive and verify the staged movement path from the accepted static grids.

Reads only the accepted, hash-verified mapper assets and the pinned startup building
catalog. Writes ``movement_path.json``, the single source of truth used by the Stage A
native probe, the Stage B tests and the Stage C live driver.

Every frozen constraint is checked here, not assumed:
  * hero/fixture separation (owner addendum C4: no coincident spawn);
  * per-segment line-of-sight clearance on the mover's faction/layer-0 grid;
  * every path point within 60 units of the human hero;
  * every path point at least 120 units from any tower;
  * measured duration at the fixture speed reaching the 3 s live criterion.

Usage: .venv/Scripts/python.exe analysis/phase7j0-native-movement/movement_path.py
"""
import json
import math
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))

from server.combat_gateway.mapper import MapperAssets  # noqa: E402

MAPS = ROOT / 'analysis/phase7c9-collision-replication/private/maps'
BUILDINGS = ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json'
TEMPLATE = ROOT / 'server/combat_gateway/damage_data.json'

# Source fixture: unit 4039, faction = enemy of the caster (CombatDamage.create_target).
MOVER_FACTION = 2
SPEED = 22.0          # damage_data.json unit_templates.4039.mods["14"] / 1000
RADIUS = 3.0          # damage_data.json radius
MODEL_RADIUS = 2.5    # damage_data.json model_radius
SIGHT = 100.0         # damage_data.json sight

# Owner addendum C4: a verified non-overlapping staging position, not the hero's own
# coordinates. Chosen from the walkable intersection of both faction grids.
HERO = (-456.0, -392.0)
START = (-442.0, -360.0)
POINTS = [(-442.0, -340.0), (-472.0, -340.0), (-472.0, -370.0)]

MAX_HERO_DISTANCE = 60.0
MIN_TOWER_DISTANCE = 120.0
MIN_SEPARATION = 6.0        # radius + model_radius: no body overlap between the two
LIVE_SECONDS = 3.0


def sha(path):
    return __import__('hashlib').sha256(Path(path).read_bytes()).hexdigest()


def towers():
    rows = json.loads(BUILDINGS.read_text())
    return [row['mapper'] for row in rows if row['sub_type'] in (631, 632, 633)]


def segment_clear(grid, a, b):
    first, second = grid.index(*a), grid.index(*b)
    if first is None or second is None:
        return False
    return bool(grid.clear(*a) and grid.clear(*b) and grid.grid_line_clear(first, second))


def building_clear(points):
    rows = json.loads(BUILDINGS.read_text())
    blocked = []
    for row in rows:
        info = row['mapper']
        radius = info.get('radius') or 0
        if not radius:
            continue
        for point in points:
            distance = math.hypot(point[0] - info['x'], point[1] - info['z'])
            if distance < radius + MODEL_RADIUS:
                blocked.append(dict(point=list(point), building=info['id'],
                                    distance=round(distance, 3), radius=radius))
    return blocked


def main():
    template = json.loads(TEMPLATE.read_text())['unit_templates']['4039']['mods']
    speed = template['14'] / 1000.0
    if speed != SPEED:
        raise SystemExit('fixture speed changed: %r' % speed)
    assets = MapperAssets(MAPS)
    mover_grid = assets.grid(MOVER_FACTION, 0)
    hero_grid = assets.grid(1, 0)
    tower_rows = towers()
    path = [START] + POINTS
    segments = []
    previous = START
    for point in POINTS:
        length = math.hypot(point[0] - previous[0], point[1] - previous[1])
        segments.append(dict(start=list(previous), end=list(point), length=round(length, 4),
                             clear=segment_clear(mover_grid, previous, point)))
        previous = point
    rows = []
    for point in path:
        rows.append(dict(point=list(point),
                         mover_clear=bool(mover_grid.clear(*point)),
                         hero_faction_clear=bool(hero_grid.clear(*point)),
                         hero_distance=round(math.hypot(point[0] - HERO[0], point[1] - HERO[1]), 3),
                         tower_distance=round(min(math.hypot(point[0] - t['x'], point[1] - t['z'])
                                                  for t in tower_rows), 3)))
    separation = round(math.hypot(START[0] - HERO[0], START[1] - HERO[1]), 3)
    length = round(sum(s['length'] for s in segments), 4)
    # Native MovePathPoints trims every point before the nearest one (Stage A, C7). If the
    # first point is not the nearest, the staged path would silently lose segments.
    trim_distances = [round(math.hypot(p[0] - START[0], p[1] - START[1]), 3) for p in POINTS]
    record = dict(
        tier='CONFIRMED (source) fixture identity; INTEGRATION staging positions',
        mover=dict(unit_id=4039, faction=MOVER_FACTION, speed=speed, radius=RADIUS,
                   model_radius=MODEL_RADIUS, sight=SIGHT, source='damage_data.json'),
        staging=dict(hero=list(HERO), fixture_start=list(START), separation=separation,
                     minimum_required=MIN_SEPARATION,
                     note='analysis-side staged position, disclosed; not the hero default spawn'),
        path=[list(point) for point in POINTS],
        trim=dict(rule='native nearest-point trim: every point before the nearest is dropped',
                  distances_from_start=trim_distances,
                  first_point_is_nearest=trim_distances[0] == min(trim_distances),
                  kept_points=[list(p) for p in
                               POINTS[trim_distances.index(min(trim_distances)):]]),
        segments=segments, points=rows,
        length=length, expected_seconds=round(length / speed, 4), required_seconds=LIVE_SECONDS,
        measured=dict(source='native_movement_oracle.json (Stage A)',
                      per_frame_step_units=2.933349609375,
                      per_frame_step_note='two f32(22.0/30) substeps per 15 Hz frame',
                      natural_end_frame=dict(placeholder='filled from the oracle after the run'),
                      arrival_tolerance_units=1.0),
        constraints=dict(max_hero_distance=MAX_HERO_DISTANCE, min_tower_distance=MIN_TOWER_DISTANCE,
                         min_separation=MIN_SEPARATION, live_seconds=LIVE_SECONDS),
        assets=dict(mapper_data_sha256=sha(ROOT / 'server/combat_gateway/mapper_data.json'),
                    buildings_sha256=sha(BUILDINGS),
                    maps_sha256={name: sha(MAPS / name) for name in
                                 ('5v5_marvel.map', 'mask-1-0.bin', 'mask-2-0.bin')}))
    checks = []
    if separation < MIN_SEPARATION:
        checks.append('fixture start overlaps the hero')
    if any(not row['mover_clear'] for row in rows):
        checks.append('a path point is not walkable for the mover faction')
    if any(not row['hero_faction_clear'] for row in rows):
        checks.append('a path point is not walkable for faction 1')
    if any(not s['clear'] for s in segments):
        checks.append('a segment is not line-of-sight clear')
    if any(row['hero_distance'] > MAX_HERO_DISTANCE for row in rows):
        checks.append('a path point is more than 60 units from the hero')
    if any(row['tower_distance'] < MIN_TOWER_DISTANCE for row in rows):
        checks.append('a path point is within 120 units of a tower')
    blocked = building_clear(path)
    if blocked:
        checks.append('a path point overlaps a building')
    if record['expected_seconds'] < LIVE_SECONDS:
        checks.append('the path is too short for the 3 s live criterion')
    if not record['trim']['first_point_is_nearest']:
        checks.append('native trim would drop the first staged segment')
    record['blocked_by_building'] = blocked
    record['checks'] = checks
    record['verdict'] = 'PASS' if not checks else 'FAIL'
    target = PHASE / 'movement_path.json'
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(verdict=record['verdict'], checks=checks, length=length,
                          seconds=record['expected_seconds'], separation=separation,
                          max_hero=max(r['hero_distance'] for r in rows),
                          min_tower=min(r['tower_distance'] for r in rows)), indent=2))
    return 0 if not checks else 1


if __name__ == '__main__':
    raise SystemExit(main())
