"""Fit and verify the native per-frame movement rule against the Stage A oracle.

Development helper only: it is not production code and it does not write evidence. It
reproduces every case's per-frame positions and faction-2 record stream, and fails loudly
if any case differs.

The rule, read off the measured data:

* ``MovePathPoints`` trims to the nearest point and emits one WALK in the issuing frame.
  ``x1`` is the pre-move position, ``x2`` the current target and ``x3`` the next target
  (or ``x2`` on the last segment). Movement starts in the same frame.
* A repeated identical path is a no-op: no record, no re-heading, no position change.
* ``StopMove`` emits STOP at the current position and ends movement.
* Substep count comes from a 33 ms clock accumulated across frames, so most frames take
  two ``speed/30`` float32 substeps but a long run occasionally takes three (C3 frame 49)
  and the following short frame one (C3 frame 54). Heading is taken once per leg from the
  client's float32 sine/cosine polynomial.
* At the *start* of a frame, a distance below 1.0 to the current target is arrival. At the
  final target it emits STOP in that frame. At an intermediate target it advances the
  target and the frame does not move; the next frame emits the fresh WALK and moves.
"""
import json
import math
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
CAPTURE = PHASE / 'private/client0/phase7j0-movement.json'

from server.combat_gateway.collision import f32, native_sincos  # noqa: E402

TOLERANCE = 1.0
SUBSTEP_MS = 33


def trim(points, position):
    points = [(p['x'], p['z']) for p in points]
    distances = [math.hypot(p[0] - position[0], p[1] - position[1]) for p in points]
    return points[distances.index(min(distances)):]


def walk(index, position, points, target):
    x2, z2 = points[target]
    x3, z3 = points[target + 1] if target + 1 < len(points) else points[target]
    return (index, 1, position[0], position[1], x2, z2, x3, z3)


def simulate(case, frames):
    step = f32(f32(case['speed']) / 30.0)
    position = (f32(case['start'][0]), f32(case['start'][1]))
    points, target = [], 0
    moving, heading, pending = False, None, False
    accumulator = 0
    records = []
    events = {e['frame']: e for e in case.get('events', [])}
    for index, frame in enumerate(frames):
        event = events.get(index)
        motion = False
        if event is not None:
            kind = event['kind']
            if kind in ('move', 'repeat'):
                candidate = trim(event['points'], position)
                if kind == 'repeat' and moving and candidate == points:
                    candidate = None
                if candidate is not None:
                    points, target, moving, heading, pending = candidate, 0, True, None, False
                    records.append(walk(index, position, points, target))
                    motion = True
            elif kind in ('stop', 'remove'):
                if kind == 'stop' and moving:
                    records.append((index, 2, position[0], position[1]))
                moving, points, target, heading, pending = False, [], 0, None, False
        if not motion and moving:
            remaining = math.hypot(points[target][0] - position[0],
                                   points[target][1] - position[1])
            if remaining < TOLERANCE:
                if target + 1 < len(points):
                    target += 1
                    heading = None
                    pending = True
                else:
                    records.append((index, 2, position[0], position[1]))
                    moving, heading, pending = False, None, False
            elif pending:
                pending = False
                heading = None
                records.append(walk(index, position, points, target))
                motion = True
            else:
                motion = True
        if motion and moving:
            x, z = position
            accumulator += frame['dt']
            count = int(accumulator // SUBSTEP_MS)
            accumulator -= count * SUBSTEP_MS
            for _ in range(count):
                tx, tz = points[target]
                if heading is None:
                    heading = native_sincos(f32(math.atan2(tz - z, tx - x)))
                co, si = heading
                x = f32(x + f32(co * step))
                z = f32(z + f32(si * step))
            position = (x, z)
        frame['sim'] = dict(x=position[0], z=position[1],
                            records=[r for r in records if r[0] == index])
    return frames


def main():
    capture = json.loads(CAPTURE.read_text())
    overall, mismatched = 0.0, []
    for entry in capture['cases']:
        simulate(entry['case'], entry['frames'])
        worst = 0.0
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
            for record in frame['sim']['records']:
                produced.append((record[0], record[1], record[2], record[3],
                                 record[4] if record[1] == 1 else 0.0,
                                 record[5] if record[1] == 1 else 0.0,
                                 record[6] if record[1] == 1 else 0.0,
                                 record[7] if record[1] == 1 else 0.0))
        same = produced == expected
        if worst or not same:
            mismatched.append(entry['case']['name'])
        overall = max(overall, worst)
        print('%-24s pos_error %.6f records %s' % (entry['case']['name'], worst,
                                                   'match' if same else 'DIFFER'))
        if not same:
            print('   expected', expected)
            print('   produced', produced)
    print('overall position error', overall, 'mismatched', mismatched)
    return 0 if overall == 0.0 and not mismatched else 1


if __name__ == '__main__':
    sys.exit(main())
