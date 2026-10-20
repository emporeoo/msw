"""Fit and verify the native per-frame movement rule against the Stage A oracle.

Development helper only: it is not production code and it does not write evidence. It
reproduces every case's per-frame positions and faction-2 record stream, and fails loudly
if any case differs.

The rule, read off the measured data (audit in ``stage_a_audit.md``):

* **Trim.** ``MovePathPoints`` drops leading points by *forward projection*: while the
  unit's offset from the first point has a positive dot product with the first segment, that
  point is dropped. C7 shows a point the unit stands on surviving while the point behind it
  is dropped.
* **WALK.** One record in the issuing frame: ``x1`` the pre-move position, ``x2`` the current
  target, ``x3`` the next target (or ``x2`` on the last segment). Movement starts at once.
  A repeated identical path is a no-op. ``StopMove`` emits STOP at the current position.
* **Substep clock.** 33 ms, accumulated only over frames that move, so a long run
  occasionally takes three substeps (C3 frame 49, exactly where a 33 ms clock puts them).
  Each substep is ``f32(speed/30)`` in float32, heading once per leg from the client's
  float32 sine/cosine polynomial.
* **Arrival.** ``distance < 1.0`` to the current target. At the final point it emits STOP,
  but *when* depends on how the substep loop ended: a break with substeps still left in the
  budget stops in that frame (C3 frame 54), while a break on the budget's last substep stops
  in the next frame (C1 frame 13, C2 frame 34).
* **Settle.** An intermediate arrival arms one settle frame before the fresh WALK, but only
  if the unit actually moved on that leg; a leg that was already complete when issued (C7
  frame 1) emits its WALK immediately.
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
    while len(points) > 1:
        ax, az = points[0]
        bx, bz = points[1]
        if (position[0] - ax) * (bx - ax) + (position[1] - az) * (bz - az) <= 0:
            break
        points.pop(0)
    return points


def walk(index, pos, points, target):
    x2, z2 = points[target]
    x3, z3 = points[target + 1] if target + 1 < len(points) else points[target]
    return (index, 1, pos[0], pos[1], x2, z2, x3, z3)


def simulate(case, frames):
    step = f32(f32(case['speed']) / 30.0)
    pos = [f32(case['start'][0]), f32(case['start'][1])]
    points, target = [], 0
    moving = False
    heading = None
    settle = 0
    moved_on_leg = False
    stop_next = False
    accumulator = 0
    records = []
    events = {e['frame']: e for e in case.get('events', [])}

    def emit_walk(index):
        nonlocal moved_on_leg
        moved_on_leg = False
        records.append(walk(index, pos, points, target))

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
                    points, target, moving, heading, settle = cand, 0, True, None, 0
                    stop_next = False
                    emit_walk(index)
                    motion = True
            elif kind in ('stop', 'remove'):
                if kind == 'stop' and moving:
                    records.append((index, 2, pos[0], pos[1]))
                moving, points, target, heading, settle = False, [], 0, None, 0
                stop_next = False
        if not motion and stop_next:
            records.append((index, 2, pos[0], pos[1]))
            stop_next = False
            moving, heading, points, target = False, None, [], 0
        elif not motion and settle:
            settle -= 1
            if settle == 0 and points and target < len(points):
                if math.hypot(points[target][0] - pos[0],
                              points[target][1] - pos[1]) < TOLERANCE:
                    if target + 1 >= len(points):
                        records.append((index, 2, pos[0], pos[1]))
                        moving, heading, points, target = False, None, [], 0
                    else:
                        target += 1
                        heading = None
                        emit_walk(index)
                        settle = 1
                else:
                    moving = True
                    heading = None
                    emit_walk(index)
        elif not motion and not moving and points and target < len(points):
            # Resume on the new leg. A leg that was already complete when issued emits its
            # WALK and settles; otherwise the WALK and motion happen in this frame.
            if math.hypot(points[target][0] - pos[0],
                          points[target][1] - pos[1]) < TOLERANCE:
                if target + 1 >= len(points):
                    records.append((index, 2, pos[0], pos[1]))
                    moving, heading, points, target = False, None, [], 0
                else:
                    target += 1
                    heading = None
                    emit_walk(index)
                    settle = 1
            else:
                moving = True
                heading = None
                emit_walk(index)
                motion = True
        elif not motion and moving:
            if math.hypot(points[target][0] - pos[0],
                          points[target][1] - pos[1]) < TOLERANCE:
                if target + 1 >= len(points):
                    records.append((index, 2, pos[0], pos[1]))
                    moving, heading, points, target = False, None, [], 0
                else:
                    target += 1
                    heading = None
                    moving = False
                    settle = 1
            else:
                motion = True
        if motion and moving:
            x, z = pos
            accumulator += frame['dt']
            count = int(accumulator // SUBSTEP_MS)
            accumulator -= count * SUBSTEP_MS
            for position in range(count):
                tx, tz = points[target]
                if heading is None:
                    heading = native_sincos(f32(math.atan2(tz - z, tx - x)))
                co, si = heading
                x = f32(x + f32(co * step))
                z = f32(z + f32(si * step))
                moved_on_leg = True
                if math.hypot(tx - x, tz - z) < TOLERANCE:
                    if target + 1 >= len(points):
                        if position < count - 1:
                            # Budget left: STOP in this frame.
                            records.append((index, 2, x, z))
                            moving, heading, points, target = False, None, [], 0
                        else:
                            # Budget exhausted: STOP belongs to the next frame.
                            stop_next = True
                    else:
                        target += 1
                        heading = None
                        moving = False
                        settle = 1
                    break
            pos = [x, z]
        frame['sim'] = dict(x=pos[0], z=pos[1],
                            records=[r for r in records if r[0] == index])
    return frames


def main():
    capture = json.loads(CAPTURE.read_text())
    overall, mismatched = 0.0, []
    for entry in capture['cases']:
        simulate(entry['case'], entry['frames'])
        worst = 0.0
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
        same = prod == exp
        if worst or not same:
            mismatched.append(entry['case']['name'])
        overall = max(overall, worst)
        print('%-24s pos_error %.6f records %s' % (entry['case']['name'], worst,
                                                   'match' if same else 'DIFFER'))
        if not same and len(exp) < 10 and len(prod) < 10:
            print('   expected', exp)
            print('   produced', prod)
    print('overall position error', overall, 'mismatched', mismatched)
    return 0 if overall == 0.0 and not mismatched else 1


if __name__ == '__main__':
    sys.exit(main())
