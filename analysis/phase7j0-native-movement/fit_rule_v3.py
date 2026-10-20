"""Analysis-only clear-segment model. See ERRATUM_SOL_2026-10-20.md.

Models the mover's own WALK/STOP stream, not sight/AOI or enemy routing.
The verifier reports those missing records as failures of the full gate.
"""
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.collision import f32, native_sincos

NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def trim(points, pos):
    points = [(f32(p['x']), f32(p['z'])) for p in points]
    nearest = min(range(len(points)), key=lambda i: sum(
        f32(f32(a - b) ** 2) for a, b in zip(points[i], pos)))
    if nearest + 1 < len(points):
        a, b = points[nearest:nearest + 2]
        if sum((a[i] - pos[i]) * (b[i] - a[i]) for i in (0, 1)) < 0:
            nearest += 1
    return points[nearest:]


def simulate(case):
    pos = [f32(v) for v in case['start']]
    yaw = 0.0
    points, target, heading = [], 0, None
    command = None
    moving, pending, present = False, False, True
    elapsed, consumed = 0, 0
    step = f32(f32(case['speed']) / 30)
    events = {e['frame']: e for e in case['events']}
    frames = []

    def walk():
        nxt = points[min(target + 1, len(points) - 1)]
        return dict(id=900001, type=1, x1=pos[0], z1=pos[1],
                    x2=points[target][0], z2=points[target][1],
                    x3=nxt[0], z3=nxt[1], speed=int(f32(case['speed']) * 100), guid=0)

    def stop():
        return dict(id=900001, type=2, x1=pos[0], z1=pos[1],
                    x2=0.0, z2=0.0, x3=0.0, z3=0.0, speed=0, guid=0)

    for index in range(case['frames']):
        records = []
        event = events.get(index)
        if event:
            if event['kind'] in ('move', 'repeat'):
                new_command = [(p['x'], p['z']) for p in event['points']]
                if new_command != command or not moving:
                    command = new_command
                    points, target = trim(event['points'], pos), 0
                    moving, pending, heading = True, False, None
                    records.append(walk())
            elif event['kind'] in ('stop', 'remove'):
                if event['kind'] == 'stop' and moving:
                    records.append(stop())
                moving, pending, points = False, False, []
                if event['kind'] == 'remove':
                    present = False

        # The deferred path queue drains once before this Update's substeps.
        if pending:
            pending, heading = False, None
            records.append(walk())

        dt = (index + 1) * 1000 // 15 - index * 1000 // 15
        elapsed += dt
        while consumed + 33 <= elapsed:
            consumed += 33
            if not moving or pending:
                continue
            tx, tz = points[target]
            dx, dz = f32(tx - pos[0]), f32(tz - pos[1])
            # Arrival is checked before a substep, including an initially complete leg.
            if f32(f32(dx * dx) + f32(dz * dz)) < 1.0:
                if target + 1 < len(points):
                    target += 1
                    pending = True
                else:
                    moving = False
                    records.append(stop())
                continue
            if heading is None:
                angle = f32(math.atan2(dz, dx))
                yaw = f32(angle + math.tau) if angle < 0 else angle
                heading = native_sincos(yaw)
            co, si = heading
            pos = [f32(pos[0] + f32(co * step)), f32(pos[1] + f32(si * step))]
        frames.append(dict(frame=index, dt=dt,
                           position=dict(x=pos[0], y=0.0, z=pos[1], o=yaw) if present else None,
                           records={'0': [], '1': [], '2': records}))
    return frames


def position_bits(pos):
    return None if pos is None else struct.pack('<4f', *(pos[k] for k in ('x', 'y', 'z', 'o')))


def semantic(record):
    keys = ['id', 'type', 'guid', 'speed', 'x1', 'z1']
    if record['type'] == 1:
        keys += ['x2', 'z2', 'x3', 'z3']
    return tuple(record[k] for k in keys)


def wire(record):
    values = [record['id'], record['type'], int(100 * record['x1']), int(100 * record['z1'])]
    if record['type'] == 1:
        values += [int(100 * record[k]) for k in ('x2', 'z2', 'x3', 'z3')]
        values.append(record['speed'])
    elif record['type'] == 4:
        values.append(record['speed'])
    return values


def main():
    label = sys.argv[1]
    if not label or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in label):
        raise ValueError('invalid label')
    out = PHASE / ('sol-diagnosis-' + label + '.json')
    if out.exists():
        raise ValueError('fresh label required')
    assert sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == NATIVE
    proofs = [('sol-native-transition-%d.txt' % n, 'sol-ghidra-transition-%d.log' % (n + 1))
              for n in (1, 2, 3)]
    proofs.append(('sol-native-arrival-predicate.txt', 'sol-ghidra-arrival.log'))
    for export_name, log_name in proofs:
        export, log = PHASE / 'private' / export_name, PHASE / 'private' / log_name
        assert export.read_text().startswith('cc69ceb71f043935514b81f97e064cd523c7482c2cee3236326ea0051046f07c')
        assert 'Discarding changes to the following read-only file: /arm64-mapped.bin' in log.read_text()
    oracle = json.loads((PHASE / 'native_movement_oracle.json').read_text())
    raw = json.loads((PHASE / 'private/client0/phase7j0-movement.json').read_text())
    assert not raw['errors'] and len(raw['cases']) == len(oracle['cases']) == 11
    baseline = subprocess.run([sys.executable, str(PHASE / 'fit_rule_v2.py')], capture_output=True)
    (PHASE / 'private' / ('sol-v2-' + label + '.txt')).write_bytes(baseline.stdout + baseline.stderr)
    assert baseline.returncode == 1
    lines = baseline.stdout.decode().splitlines()
    baseline_exact = [line.split()[0] for line in lines
                      if 'pos_error 0.000000 records match' in line]
    assert len(baseline_exact) == 4
    rows = []
    for actual, captured in zip(oracle['cases'], raw['cases']):
        assert actual['case'] == captured['case']
        assert len(actual['frames']) == len(captured['frames'])
        predicted = simulate(actual['case'])
        assert len(predicted) == len(actual['frames'])
        bad_positions, bad_own, bad_all, bad_wire = [], [], [], []
        counts = {f: {} for f in ('0', '1', '2')}
        worst = 0.0
        for expected, source, model in zip(actual['frames'], captured['frames'], predicted):
            for k in ('frame', 'elapsed', 'dt', 'issued', 'position', 'observer'):
                assert expected[k] == source[k]
            assert expected['records'] == {k: v for k, v in source['records'].items() if v}
            assert expected['dt'] == model['dt'] and expected['frame'] == model['frame']
            index = expected['frame']
            if position_bits(expected['position']) != position_bits(model['position']):
                bad_positions.append(index)
            if expected['position'] and model['position']:
                worst = max(worst, math.hypot(*(expected['position'][k] - model['position'][k] for k in ('x', 'z'))))
            own = [r for r in expected['records'].get('2', []) if r['id'] == 900001 and r['type'] in (1, 2)]
            if [semantic(r) for r in own] != [semantic(r) for r in model['records']['2']]:
                bad_own.append(index)
            for faction in ('0', '1', '2'):
                exp = expected['records'].get(faction, [])
                prod = model['records'][faction]
                for r in exp:
                    kind = str(r['type'])
                    counts[faction][kind] = counts[faction].get(kind, 0) + 1
                if exp != prod:
                    bad_all.append([index, faction])
                if [wire(r) for r in exp] != [wire(r) for r in prod]:
                    bad_wire.append([index, faction])
        row = dict(case=actual['case']['name'], frames=len(predicted), max_xz_error=worst,
                   position_bit_mismatch_frames=bad_positions, own_movement_mismatch_frames=bad_own,
                   all_raw_record_mismatch_frame_factions=bad_all,
                   all_source_wire_record_mismatch_frame_factions=bad_wire,
                   observed_record_counts_by_faction_and_type=counts,
                   full_gate_exact=not (bad_positions or bad_all or bad_wire))
        rows.append(row)
        print(row['case'], 'position', len(bad_positions), 'own WALK/STOP', len(bad_own), 'all records', len(bad_all))
    inputs = [Path(__file__), ROOT / 'server/combat_gateway/collision.py',
              PHASE / 'native_movement_oracle.json', PHASE / 'fit_rule_v2.py',
              PHASE / 'private/client0/phase7j0-movement.json']
    inputs += sorted((PHASE / 'private').glob('sol-native-transition-*.txt'))
    inputs += sorted((PHASE / 'private').glob('sol-ghidra-transition-*.log'))
    inputs += [PHASE / 'private/sol-native-arrival-predicate.txt', PHASE / 'private/sol-ghidra-arrival.log']
    result = dict(date='2026-10-20', tier='CONFIRMED comparison; analysis model only',
                  native_sha256=NATIVE, raw_oracle_payloads_identical=True,
                  baseline_returncode=baseline.returncode,
                  baseline_exact_cases=baseline_exact, baseline_failing_cases=11 - len(baseline_exact),
                  frame_slots=sum(len(c['frames']) for c in oracle['cases']),
                  present_position_samples=sum(f['position'] is not None for c in oracle['cases'] for f in c['frames']),
                  position_exact_cases=sum(not r['position_bit_mismatch_frames'] for r in rows),
                  own_movement_exact_cases=sum(not r['own_movement_mismatch_frames'] for r in rows),
                  full_gate_exact_cases=sum(r['full_gate_exact'] for r in rows),
                  full_gate_ready=all(r['full_gate_exact'] for r in rows),
                  unsupported='Sight/AOI and enemy-faction routing are not modeled; counted as mismatches, never excluded.',
                  hashes={p.relative_to(ROOT).as_posix(): sha(p) for p in inputs}, cases=rows)
    out.write_text(json.dumps(result, indent=2) + '\n')
    print('position exact', result['position_exact_cases'], 'own movement exact', result['own_movement_exact_cases'],
          'FULL GATE', result['full_gate_exact_cases'], '/ 11')
    return 0 if result['full_gate_ready'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
