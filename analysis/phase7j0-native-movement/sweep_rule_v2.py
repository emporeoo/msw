"""Test the small set of remaining structural combinations against the Stage A oracle.

Development helper only. Every candidate is a documented reading of the measured data; a
candidate is accepted only if it reproduces all 11 cases' positions and records exactly.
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


def trim(points, position):
    points = [(p['x'], p['z']) for p in points]
    d = [math.hypot(p[0] - position[0], p[1] - position[1]) for p in points]
    return points[d.index(min(d)):]


def simulate(case, frames, accrue, reset_leg, arrival, tol=1.0, period=33):
    step = f32(f32(case['speed']) / 30.0)
    pos = [f32(case['start'][0]), f32(case['start'][1])]
    points, target = [], 0
    moving = heading = pending = False
    heading = None
    pending = False
    acc = 0
    records = []
    events = {e['frame']: e for e in case.get('events', [])}
    for index, frame in enumerate(frames):
        event = events.get(index)
        motion = False
        if event is not None:
            kind = event['kind']
            if kind in ('move', 'repeat'):
                cand = trim(event['points'], pos)
                if kind == 'repeat' and moving and cand == points:
                    cand = None
                if cand is not None:
                    points, target, moving, heading, pending = cand, 0, True, None, False
                    if reset_leg:
                        acc = 0
                    x2, z2 = points[0]
                    x3, z3 = points[1] if len(points) > 1 else points[0]
                    records.append((index, 1, pos[0], pos[1], x2, z2, x3, z3))
                    motion = True
            elif kind in ('stop', 'remove'):
                if kind == 'stop' and moving:
                    records.append((index, 2, pos[0], pos[1]))
                moving, points, target, heading, pending = False, [], 0, None, False
        if not motion and moving:
            if pending:
                pending = False
                heading = None
                x2, z2 = points[target]
                x3, z3 = points[target + 1] if target + 1 < len(points) else points[target]
                records.append((index, 1, pos[0], pos[1], x2, z2, x3, z3))
                motion = True
            elif arrival == 'start' and math.hypot(points[target][0] - pos[0],
                                                   points[target][1] - pos[1]) < tol:
                if target + 1 < len(points):
                    target += 1
                    heading = None
                    pending = True
                else:
                    records.append((index, 2, pos[0], pos[1]))
                    moving, heading = False, None
            else:
                motion = True
        if motion and moving:
            x, z = pos
            if accrue == 'always' or (accrue == 'moving'):
                acc += frame['dt']
            count = int(acc // period)
            acc -= count * period
            for _ in range(count):
                tx, tz = points[target]
                if heading is None:
                    heading = native_sincos(f32(math.atan2(tz - z, tx - x)))
                co, si = heading
                x = f32(x + f32(co * step))
                z = f32(z + f32(si * step))
                if arrival == 'loop' and math.hypot(tx - x, tz - z) < tol:
                    if target + 1 < len(points):
                        target += 1
                        heading = None
                        pending = True
                        moving = False
                    else:
                        moving = False
                        heading = None
                        records.append((index + 1, 2, x, z))
                    break
            pos = [x, z]
        elif accrue == 'always':
            acc += frame['dt']
        frame['sim'] = dict(x=pos[0], z=pos[1],
                            records=[r for r in records if r[0] == index])
    return frames


def evaluate(capture, **opt):
    worst, bad = 0.0, []
    for entry in capture['cases']:
        simulate(entry['case'], entry['frames'], **opt)
        exp, prod = [], []
        for frame in entry['frames']:
            o = frame['position']
            if o:
                worst = max(worst, math.hypot(frame['sim']['x'] - o['x'],
                                              frame['sim']['z'] - o['z']))
            for r in frame['records'].get('2', []):
                exp.append((frame['frame'], r['type'], r['x1'], r['z1'],
                            r['x2'] if r['type'] == 1 else 0.0,
                            r['z2'] if r['type'] == 1 else 0.0,
                            r['x3'] if r['type'] == 1 else 0.0,
                            r['z3'] if r['type'] == 1 else 0.0))
            for r in frame['sim']['records']:
                prod.append((r[0], r[1], r[2], r[3],
                             r[4] if r[1] == 1 else 0.0, r[5] if r[1] == 1 else 0.0,
                             r[6] if r[1] == 1 else 0.0, r[7] if r[1] == 1 else 0.0))
        if prod != exp:
            bad.append(entry['case']['name'])
    return worst, bad


def main():
    capture = json.loads(CAPTURE.read_text())
    winners = []
    for accrue, reset, arrival in itertools.product(
            ('always', 'moving', 'none'), (True, False), ('start', 'loop')):
        if accrue == 'none' and arrival == 'loop':
            pass
        worst, bad = evaluate(capture, accrue=accrue, reset_leg=reset, arrival=arrival)
        tag = '%-6s reset=%-5s arrival=%-5s' % (accrue, reset, arrival)
        print('%s err=%.6f bad=%s' % (tag, worst, bad[:3]))
        if worst == 0.0 and not bad:
            winners.append(dict(accrue=accrue, reset_leg=reset, arrival=arrival))
    print()
    print('EXACT:', json.dumps(winners, indent=1))
    return 0 if winners else 1


if __name__ == '__main__':
    sys.exit(main())
