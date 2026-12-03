"""Prospective held-out nonflat 15 Hz fixtures, with unchanged OD-A1 bounds."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NATIVE_DIR = ROOT / 'analysis/phase7k0b-native-contracts'
sys.path[:0] = [str(ROOT), str(NATIVE_DIR)]
import domain_sweep_v9 as v9
import force_rate_v14 as rate
from server.combat_gateway.collision import f32

FROZEN = HERE / 'force_nonflat_frozen_c3.json'
CAPTURE = HERE / 'private/session0/phase7k0-b-force-nonflat-c3.json'
SEED = 97031


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def specs():
    rng = random.Random(SEED)
    terrain = v9.terrain()
    rows = []
    for side in (-1, 1):
        for rising in (True, False):
            selected = []
            for _ in range(10000):
                start = [round(side * 475 + rng.uniform(-65, 65), 3) for _ in range(2)]
                heading = round(rng.uniform(-math.pi, math.pi), 6)
                distance = round(rng.uniform(8, 64), 3)
                x, z = start
                tx, tz = f32(x + math.cos(heading) * distance), f32(z + math.sin(heading) * distance)
                if not all(-545 < a < 545 for a in (*start, tx, tz)):
                    continue
                if not terrain.grid.clear(x, z) or not terrain.grid.clear(tx, tz):
                    continue
                delta = terrain.sample(tx, tz) - terrain.sample(x, z)
                if (delta <= 1 if rising else delta >= -1):
                    continue
                spec = dict(id='nonflat-%02d' % (len(rows) + len(selected)), kind='force', start=start,
                            heading=heading, distance=distance, source_spell=100121, speed_rate=.5,
                            target_pos_offset=150., time_ms=400, yard_to_meter=.1)
                base = rate.model.forecast(spec, terrain)
                if base['resolved'] != base['requested']:
                    continue
                selected.append(spec)
                if len(selected) == 6:
                    break
            assert len(selected) == 6
            rows.extend(selected)
    return rows


def forecast():
    assert sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == v9.NATIVE
    terrain = v9.terrain()
    rows = []
    for spec in specs():
        base = rate.model.forecast(spec, terrain)
        frames = rate.substeps(base)
        for frame in frames:
            elapsed = (frame['frame'] + 1) * 1000 // 15
            e = base['expression']
            ended = elapsed // 33 * 33 / 1000 >= e['duration']
            t = min(elapsed // 33 * 33 / 1000, e['duration'])
            h = terrain.sample(frame['x'], frame['z'])
            vertical = e['height_speed'] * t + (e['height_acc'] * .5 - 1 / 10000) * t * t
            frame['y'] = h if ended else max(h, f32(base['start'][1] + vertical))
            frame['terrain'] = h
            frame['records'] = [dict(type=5, speed=r['code'], id=900001, guid=0,
                                     x1=r['x'], z1=r['z'], x2=0., z2=0., x3=0., z3=0.)
                                for r in frame['records']]
        rows.append(dict(input=spec, start=base['start'], resolved=base['resolved'],
                         branch=base['branch'], frames=frames))
    deps = v9.dependencies()
    tooling = [ROOT / p for p in (
        'analysis/phase7k0-kit-contract/live/device_session.py',
        'analysis/phase7d2-removal-lifecycle/device_probe.py',
        'dev-overrides/prepare.py', 'dev-overrides/build_nxs.py',
        'tools/msw_marshal27.py', 'tools/msw_rotor.py', 'tools/msw_script_decoder.py',
        'tools/msw_opcode_map.json')]
    tooling.extend(sorted((ROOT / 'dev-overrides/src').glob('*.py')))
    for p in (Path(__file__), NATIVE_DIR / 'force_rate_v14.py', NATIVE_DIR / 'force_probe_v14.py',
              HERE / 'build_nonflat_c3.py', HERE / 'device_session_c3.py', *tooling):
        deps[p.relative_to(ROOT).as_posix()] = sha(p)
    return dict(seed=SEED, cases=rows, dependencies=deps, native_sha256=v9.NATIVE,
                candidate='GB extension evidence only, owner approval required', owner_approved=False,
                bounds=dict(xz=.000031, y=.000002, trans_position=.000031))


def compare(data, frozen):
    assert frozen == forecast(), 'post-freeze dependency or prediction drift'
    assert data['native_sha256'] == v9.NATIVE and data['run_env'] == 0 and data['fps'] == 30
    assert data['version'] == 14
    assert data['repetitions'] == 2 and not data['errors']
    count = len(frozen['cases'])
    assert len(data['cases']) == count * 2
    result = []
    for index, want in enumerate(frozen['cases']):
        row, again = data['cases'][index], data['cases'][index + count]
        strip = lambda value: {k: v for k, v in value.items() if k != 'repetition'}
        assert row['repetition'] == 0 and again['repetition'] == 1
        assert strip(row) == strip(again), 'nonidentical repetition'
        assert row['input'] == want['input']
        assert row['returns'] == dict(add_source=True, translate=True), 'unexpected native return'
        assert not row['start_obstacle']
        assert row['resolved_destination'] == want['resolved'] and row['branch'] == want['branch']
        assert row['initial_position'] == dict(x=want['start'][0], y=want['start'][1],
                                               z=want['start'][2], r=0., o=0.)
        assert len(row['frames']) == len(want['frames']) == 9
        xz = y = trans = 0.
        for got, predicted in zip(row['frames'], want['frames']):
            assert got['frame'] == predicted['frame']
            pos = got['position']
            assert set(pos) == {'x', 'y', 'z', 'r', 'o'} and pos['r'] == pos['o'] == 0
            assert all(type(v) in (int, float) and math.isfinite(v) for v in pos.values()), 'nonfinite position'
            assert type(got['terrain_height']) in (int, float) and math.isfinite(got['terrain_height'])
            xz = max(xz, *(abs(pos[k] - predicted[k]) for k in ('x', 'z')))
            y = max(y, abs(pos['y'] - predicted['y']))
            assert set(got['records']) == {'0', '1', '2'}
            fields = {'type', 'speed', 'id', 'guid', 'x1', 'z1', 'x2', 'z2', 'x3', 'z3'}
            for records in got['records'].values():
                assert isinstance(records, list), 'record container'
                for record in records:
                    assert isinstance(record, dict) and set(record) == fields, 'record shape'
                    assert all(type(v) in (int, float) and math.isfinite(v)
                               for v in record.values()), 'nonfinite movement record'
            assert len(got['records']['1']) == len(predicted['records'])
            for r, p in zip(got['records']['1'], predicted['records']):
                assert set(r) == set(p)
                for key in p:
                    if key in ('x1', 'z1'):
                        trans = max(trans, abs(r[key] - p[key]))
                    else:
                        assert r[key] == p[key], ('TRANS field mismatch', index, got['frame'], key)
        result.append(dict(id=want['input']['id'], max_xz=xz, max_y=y, max_trans_position=trans,
                           within_unchanged_bounds=xz <= .000031 and y <= .000002 and trans <= .000031))
    return dict(cases=result, passed=all(r['within_unchanged_bounds'] for r in result),
                identical_repetitions=True, event_frames_and_other_trans_fields_exact=True,
                capture_sha256=sha(CAPTURE), frozen_sha256=sha(FROZEN), owner_approved=False,
                scope='24 nonflat fixtures, 9 frames each; own faction TRANS only; no crash path or live ability proof')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['freeze', 'compare', 'check'])
    args = parser.parse_args()
    if args.mode == 'freeze':
        assert not CAPTURE.exists()
        with FROZEN.open('x', encoding='utf-8') as stream:
            json.dump(forecast(), stream, indent=2)
            stream.write('\n')
        print('Frozen24 held-out nonflat fixtures before capture')
    else:
        result = compare(json.loads(CAPTURE.read_text()), json.loads(FROZEN.read_text()))
        out = HERE / 'force_nonflat_comparison_c3.json'
        text = json.dumps(result, indent=2) + '\n'
        if args.mode == 'check':
            assert out.read_text() == text
        else:
            with out.open('x', encoding='utf-8') as stream:
                stream.write(text)
        print(json.dumps(result, indent=2))
