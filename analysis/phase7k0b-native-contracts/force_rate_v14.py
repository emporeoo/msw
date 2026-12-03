"""v14: prospective test of the 30 FPS sub-step model under 15 Hz Update deltas.

Derived after the v13 frozen hypotheses failed (preserved in force_rate_comparison_v13.json):
each Update runs sub-steps at every 33 ms multiple up to elapsed // 33 * 33; each sub-step
emits one own-faction TRANS update (code 3) at t = 33 j ms; the step reaching the duration
emits an update at the duration followed by the end (6); the first Update also begins (2).
The unit position after an Update is the last sub-step's position. Fresh seed, frozen before
the session15 capture. Not owner approved.
"""
import argparse
import json
import math
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import domain_sweep_v9 as v9
import force_forecast_v7 as model
from server.combat_gateway.collision import f32, native_sincos

CAPTURE = HERE / 'private/session15/phase7k0-b-force-v14.json'
SEED, CASES, FRAMES = 97014, 16, 9


def specs():
    grid = v9.terrain().grid
    rng = random.Random(SEED)
    return [dict(id='rate-force-%02d' % i, kind='force', start=v9.clear_point(rng, grid),
                 heading=round(rng.uniform(-math.pi, math.pi), 6), distance=round(rng.uniform(8., 64.), 3),
                 source_spell=100121, speed_rate=0.5, target_pos_offset=150.0, time_ms=400, yard_to_meter=0.1)
            for i in range(CASES)]


def position(base, t):
    e = base['expression']
    co, si = native_sincos(e['orientation'])
    distance = e['start_speed'] * t + e['acceleration'] * t * t / 2
    return f32(base['start'][0] + f32(distance * co)), f32(base['start'][2] + f32(distance * si))


def substeps(base, frames=FRAMES, rate=15):
    duration = base['expression']['duration']
    out, done, step = [], False, 0
    for k in range(frames):
        elapsed = (k + 1) * 1000 // rate
        records = [(2, base['start'][0], base['start'][2])] if k == 0 else []
        while not done and (step + 1) * 33 <= elapsed // 33 * 33:
            step += 1
            t = step * 33 / 1000.
            if t >= duration:
                x, z = position(base, duration)
                records += [(3, x, z), (6, x, z)]
                done = True
            else:
                records.append((3, *position(base, t)))
        x, z = position(base, min(step * 33 / 1000., duration))
        out.append(dict(frame=k, x=x, z=z, records=[dict(code=c, x=px, z=pz) for c, px, pz in records]))
    return out


def forecast():
    terrain = model.terrain(v9.buildings())
    rows = []
    for spec in specs():
        base = model.forecast(spec, terrain)
        rows.append(dict(input=spec, resolved=base['resolved'], branch=base['branch'], frames=substeps(base)))
    deps = {p.relative_to(ROOT).as_posix(): v9.sha(p) for p in (Path(__file__), HERE / 'force_probe_v14.py')}
    deps.update(v9.dependencies())
    return dict(cases=rows, owner_approved=False, dependencies=deps)


def compare_rows(rows, wanted):
    out = []
    for want, row in zip(wanted, rows):
        assert row['input'] == want['input']
        xz, code_errors = 0., 0
        for actual, predicted in zip(row['frames'], want['frames']):
            pos = actual['position']
            xz = max(xz, abs(pos['x'] - predicted['x']), abs(pos['z'] - predicted['z']))
            got = actual['records']['1']
            if [r['speed'] for r in got] != [r['code'] for r in predicted['records']]:
                code_errors += 1
                continue
            for r, p in zip(got, predicted['records']):
                xz = max(xz, abs(r['x1'] - p['x']), abs(r['z1'] - p['z']))
        out.append(dict(id=want['input']['id'], start_clear=not row['start_obstacle'],
                        landing_exact=row['resolved_destination'] == want['resolved'],
                        branch_exact=row['branch'] == want['branch'], max_xz=xz, event_frame_errors=code_errors,
                        within_v7_xz=xz <= .000031 and code_errors == 0))
    return out


def compare():
    frozen = json.loads((HERE / 'force_rate_frozen_v14.json').read_text())
    assert frozen == forecast(), 'drift after freeze'
    data = json.loads(CAPTURE.read_text())
    assert data['native_sha256'] == v9.NATIVE and data['run_env'] == 0 and not data['errors']
    assert len(data['cases']) == 2 * CASES
    strip = lambda r: {k: v for k, v in r.items() if k != 'repetition'}
    out = compare_rows(data['cases'][:CASES], frozen['cases'])
    summary = dict(cases=CASES, landing_exact=sum(r['landing_exact'] for r in out),
                   branch_exact=sum(r['branch_exact'] for r in out), within=sum(r['within_v7_xz'] for r in out),
                   max_xz=max(r['max_xz'] for r in out), event_frame_errors=sum(r['event_frame_errors'] for r in out))
    return dict(cases=out, summary=summary, capture_sha256=v9.sha(CAPTURE), owner_approved=False,
                identical_repetitions=all(strip(a) == strip(b) for a, b in zip(data['cases'][:CASES], data['cases'][CASES:])))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['freeze', 'compare', 'check'])
    args = parser.parse_args()
    if args.mode == 'freeze':
        assert not CAPTURE.exists()
        with (HERE / 'force_rate_frozen_v14.json').open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(forecast(), indent=2) + '\n')
        print('Frozen v14')
    else:
        result = json.dumps(compare(), indent=2) + '\n'
        target = HERE / 'force_rate_comparison_v14.json'
        if args.mode == 'check':
            assert target.read_text(encoding='utf-8') == result
        else:
            with target.open('x', encoding='utf-8') as stream:
                stream.write(result)
        print(json.dumps(json.loads(result)['summary'], indent=2))
