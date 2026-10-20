"""Phase 7J-1 research: lane polylines against the accepted static collision grids.

Research-only. Uses the project's own ``MapperAssets``/``MapGrid.line_clear`` (the 7C-9
native-exact static collision port used by the 7J-0 mover guard) over the private,
hash-verified mapper assets. No recovered code runs. Reads the waypoint lists and spawn
positions from ``wave_research_data.json`` (this folder).

For each faction, lane, and the source path a spawned soldier receives
(``InitAllWayPoints``: F1 forward, F2 reversed; ``MovePathPoints`` trims to the forward
nearest point), it reports whether each segment is straight-line clear on layer 0, the
segment length, and total walk time at the native 22/30 per 33 ms step (22 units/s).

Output: ``lane_geometry.json``.
"""
import json
import math
import sys
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))

from server.combat_gateway.mapper import MapperAssets  # noqa: E402
from server.combat_gateway.collision import f32  # noqa: E402

ASSETS = ROOT / 'analysis/phase7c9-collision-replication/private/maps'
SPEED = 22.0


def trim(points, pos):
    """The 7J-0 production forward trim (``AIMovement._trim``), restated for research."""
    nearest = min(range(len(points)), key=lambda i: f32(sum(
        f32(f32(a - b) ** 2) for a, b in zip(points[i], pos))))
    if nearest + 1 < len(points):
        a, b = points[nearest:nearest + 2]
        if sum((a[i] - pos[i]) * (b[i] - a[i]) for i in (0, 1)) < 0:
            nearest += 1
    return list(points[nearest:])


def main():
    data = json.loads((PHASE / 'wave_research_data.json').read_text(encoding='utf-8'))
    assets = MapperAssets(ASSETS)
    out = dict(status='research; project collision port over hash-verified private assets',
               speed_units_per_s=SPEED, lanes={})
    spawns = {}
    for event in data['events'].values():
        if event.get('init_spawn_time', 0) > 30:
            continue
        key = (event['faction'], event['way_point_id'])
        spawns.setdefault(key, tuple(event['pos']))
    for (faction, way), pos in sorted(spawns.items()):
        grid = assets.grid(faction, 0)
        raw = [tuple(p) for p in data['waypoints'][str(way)]]
        path = raw if faction == 1 else raw[::-1]
        start = (float(pos[0]), float(pos[2]))
        trimmed = trim([(f32(x), f32(z)) for x, z in path], start)
        segments = []
        previous = start
        total = 0.0
        for point in trimmed:
            length = math.hypot(point[0] - previous[0], point[1] - previous[1])
            segments.append(dict(a=list(previous), b=list(point), length=round(length, 3),
                                 clear=grid.line_clear(previous, point),
                                 start_cell_clear=grid.clear(*previous),
                                 end_cell_clear=grid.clear(*point)))
            total += length
            previous = point
        out['lanes']['F%d-way%d' % (faction, way)] = dict(
            spawn=list(pos), spawn_xz=list(start), source_points=len(path),
            trimmed_points=len(trimmed), dropped=len(path) - len(trimmed),
            all_clear=all(s['clear'] for s in segments), total_length=round(total, 3),
            walk_seconds=round(total / SPEED, 2), segments=segments)
    (PHASE / 'lane_geometry.json').write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
    for name, lane in out['lanes'].items():
        print(name, 'clear' if lane['all_clear'] else 'BLOCKED', lane['trimmed_points'],
              lane['total_length'], lane['walk_seconds'],
              [i for i, s in enumerate(lane['segments']) if not s['clear']])


if __name__ == '__main__':
    main()
