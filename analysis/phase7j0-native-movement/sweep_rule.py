"""Search the small space of structural rule choices for an exact Stage A match.

Development helper only. Each candidate is a documented, plausible reading of the measured
data; the winner must reproduce every case's positions *and* its faction-2 record stream
exactly. Nothing is invented: a candidate that does not reproduce the oracle is rejected.
"""
import itertools
import json
import math
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
CAPTURE = PHASE / 'private/client0/phase7j0-movement.json'

from server.combat_gateway.collision import f32, native_sincos  # noqa: E402


def trim(points, position, mode):
    points = [(p['x'], p['z']) for p in points]
    if mode == 'nearest':
        distances = [math.hypot(p[0] - position[0], p[1] - position[1]) for p in points]
        return points[distances.index(min(distances)):]
    while len(points) > 1:
        ax, az = points[0]
        bx, bz = points[1]
        if (position[0] - ax) * (bx - ax) + (position[1] - az) * (bz - az) <= 0:
            break
        points.pop(0)
    return points


def simulate(case, frames, opt):
    step = f32(f32(case['speed']) / 30.0)
    position = (f32(case['start'][0]), f32(case['start'][1]))
    points, target = [], 0
    moving, heading, pending = False, None, False
    acc = 0
    records = []
    events = {e['frame']: e for e in case.get('events', [])}
    for index, frame in enumerate(frames):
        event = events.get(index)
        motion = False
        if event is not None:
            kind = event['kind']
            if kind in ('move', 'repeat'):
                candidate = trim(event['points'], position, opt['trim'])
                if kind == 'repeat' and moving and candidate == points:
                    candidate = None
                if candidate is not None:
                    points, target, moving, heading, pending = candidate, 0, True, None, False
                    x2, z2 = points[0]
                    x3, z3 = points[1] if len(points) > 1 else points[0]
                    records.append((index, 1, position[0], position[1], x2, z2, x3, z3))
                    motion = True
            elif kind in ('stop', 'remove'):
                if kind == 'stop' and moving:
                    records.append((index, 2, position[0], position[1]))
                moving, points, target, heading, pending = False, [], 0, None, False
        if not motion and moving and opt['check'] == 'before':
            if math.hypot(points[target][0] - position[0],
                          points[target][1] - position[1]) < 1.0:
                if target + 1 < len(points):
                    target += 1
                    heading, pending = None, True
                else:
                    records.append((index, 2, position[0], position[1]))
                    moving, heading = False, None
            else:
                if pending and opt['pending'] == 'walk':
                    pending = False
                    x2, z2 = points[target]
                    x3, z3 = points[target + 1] if target + 1 < len(points) else points[target]
                    records.append((index, 1, position[0], position[1], x2, z2, x3, z3))
                motion = True
        elif not motion and moving:
            if pending and opt['pending'] == 'walk':
                pending = False
                x2, z2 = points[target]
                x3, z3 = points[target + 1] if target + 1 < len(points) else points[target]
                records.append((index, 1, position[0], position[1], x2, z2, x3, z3))
            motion = True
        if motion and moving:
            x, z = position
            if opt['steps'] == 'two':
                count = 2
            else:
                acc += frame['dt']
                count = acc // 33
                acc -= count * 33
            for _ in range(int(count)):
                tx, tz = points[target]
                if heading is None:
                    heading = native_sincos(f32(math.atan2(tz - z, tx - x)))
                co, si = heading
                x = f32(x + f32(co * step))
                z = f32(z + f32(si * step))
                if opt['check'] == 'after' and math.hypot(tx - x, tz - z) < 1.0:
                    if target + 1 < len(points):
                        target += 1
                        heading, pending = None, True
                    else:
                        records.append((index, 2, x, z))
                        moving, heading = False, None
                    break
            position = (x, z)
        frame['sim'] = dict(x=position[0], z=position[1],
                            records=[r for r in records if r[0] == index])
    return frames


def evaluate(capture, opt):
    worst = 0.0
    bad = []
    for entry in capture['cases']:
        simulate(entry['case'], entry['frames'], opt)
        expected, produced = [], []
        for frame in entry['frames']:
            observed = frame['position']
            if observed is not None:
                worst = max(worst, math.hypot(frame['sim']['x'] - observed['x'],
                                              frame['sim']['z'] - observed['z']))
            for record in frame['records'].get('2', []):
                expected.append((frame['frame'], record['type'], record['x1'], record['z1'],
                                 record['x2'] if record['type'] == 1 else 0.0,
                                 record['z2'] if record['type'] == 1 else 0.0,
                                 record['x3'] if record['type'] == 1 else 0.0,
                                 record['z3'] if record['type'] == 1 else 0.0))
            produced.extend(frame['sim']['records'])
        if produced != expected:
            bad.append(entry['case']['name'])
    return worst, bad


def main():
    capture = json.loads(CAPTURE.read_text())
    winners = []
    for trim_mode, check, steps, pending in itertools.product(
            ('nearest', 'project'), ('before', 'after'), ('two', 'accum'), ('walk', 'none')):
        opt = dict(trim=trim_mode, check=check, steps=steps, pending=pending)
        worst, bad = evaluate(capture, opt)
        if worst == 0.0 and not bad:
            winners.append(opt)
        print('%-8s %-6s %-5s %-4s -> err %.4f bad %s' % (
            trim_mode, check, steps, pending, worst, bad[:3]))
    print()
    print('exact:', json.dumps(winners, indent=1))
    return 0 if winners else 1


if __name__ == '__main__':
    sys.exit(main())
