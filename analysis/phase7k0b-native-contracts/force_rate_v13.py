"""v13: spl2 expression sampling under the project's 15 Hz Update deltas (66/67 ms).

All v7/v9 force captures used Update deltas of 33/34 ms (FPS 30). The project scheduler
steps at 15 Hz while the source server sets mapper FPS 30. Hypotheses frozen before the
session14 capture:
  quantized: t = min((elapsed // 33 * 33) / 1000, duration)  (the v7 sampling formula)
  continuous: t = min(elapsed / 1000, duration)
Landing/branch are rate-independent and re-checked against the v7 model. Not owner approved.
"""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import domain_sweep_v9 as v9
import force_forecast_v7 as model
from server.combat_gateway.collision import f32, native_sincos

CAPTURE = HERE / 'private/session14/phase7k0-b-force-v13.json'
CASES, FRAMES = 12, 9
HYPOTHESES = ('quantized', 'continuous')


def specs():
    return v9.force_specs(v9.terrain().grid)[:CASES]


def frames(base, hypothesis, terrain):
    e = base['expression']
    start = base['start']
    co, si = native_sincos(e['orientation'])
    out = []
    ended = False
    for k in range(FRAMES):
        elapsed = (k + 1) * 1000 // 15
        raw = elapsed // 33 * 33 / 1000. if hypothesis == 'quantized' else elapsed / 1000.
        t = min(raw, e['duration'])
        distance = e['start_speed'] * t + e['acceleration'] * t * t / 2
        x, z = f32(start[0] + f32(distance * co)), f32(start[2] + f32(distance * si))
        codes = ([2] if k == 0 else [])
        if not ended:
            codes.append(3)
            if raw >= e['duration']:
                codes.append(6)
                ended = True
        out.append(dict(frame=k, x=x, z=z, codes=codes))
    return out


def forecast():
    terrain = model.terrain(v9.buildings())
    rows = []
    for spec in specs():
        base = model.forecast(spec, terrain)
        rows.append(dict(input=spec, requested=base['requested'], resolved=base['resolved'], branch=base['branch'],
                         hypotheses={h: frames(base, h, terrain) for h in HYPOTHESES}))
    deps = {p.relative_to(ROOT).as_posix(): v9.sha(p) for p in (Path(__file__), HERE / 'force_probe_v13.py')}
    deps.update(v9.dependencies())
    return dict(cases=rows, owner_approved=False, dependencies=deps)


def compare():
    frozen = json.loads((HERE / 'force_rate_frozen_v13.json').read_text())
    assert frozen == forecast(), 'drift after freeze'
    data = json.loads(CAPTURE.read_text())
    assert data['native_sha256'] == v9.NATIVE and data['run_env'] == 0 and not data['errors']
    assert len(data['cases']) == 2 * CASES
    strip = lambda r: {k: v for k, v in r.items() if k != 'repetition'}
    out = []
    for want, row in zip(frozen['cases'], data['cases'][:CASES]):
        assert row['input'] == want['input']
        result = dict(id=want['input']['id'], landing_exact=row['resolved_destination'] == want['resolved'],
                      branch_exact=row['branch'] == want['branch'], frames=len(row['frames']))
        for h in HYPOTHESES:
            xz, code_errors = 0., 0
            for actual, predicted in zip(row['frames'], want['hypotheses'][h]):
                pos = actual['position']
                xz = max(xz, abs(pos['x'] - predicted['x']), abs(pos['z'] - predicted['z']))
                codes = [r['speed'] for r in actual['records']['1']]
                code_errors += codes != predicted['codes']
                for record in actual['records']['1']:
                    if record['speed'] != 2:
                        xz = max(xz, abs(record['x1'] - predicted['x']), abs(record['z1'] - predicted['z']))
            result[h] = dict(max_xz=xz, event_frame_errors=code_errors,
                             within_v7_xz=xz <= .000031 and code_errors == 0)
        out.append(result)
    summary = dict(cases=CASES, landing_exact=sum(r['landing_exact'] for r in out),
                   branch_exact=sum(r['branch_exact'] for r in out),
                   **{h + '_within': sum(r[h]['within_v7_xz'] for r in out) for h in HYPOTHESES},
                   **{h + '_max_xz': max(r[h]['max_xz'] for r in out) for h in HYPOTHESES})
    return dict(cases=out, summary=summary, capture_sha256=v9.sha(CAPTURE), owner_approved=False,
                identical_repetitions=all(strip(a) == strip(b) for a, b in zip(data['cases'][:CASES], data['cases'][CASES:])))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['freeze', 'compare', 'check'])
    args = parser.parse_args()
    if args.mode == 'freeze':
        assert not CAPTURE.exists()
        with (HERE / 'force_rate_frozen_v13.json').open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(forecast(), indent=2) + '\n')
        print('Frozen v13')
    else:
        result = json.dumps(compare(), indent=2) + '\n'
        target = HERE / 'force_rate_comparison_v13.json'
        if args.mode == 'check':
            assert target.read_text(encoding='utf-8') == result
        else:
            with target.open('x', encoding='utf-8') as stream:
                stream.write(result)
        print(json.dumps(json.loads(result)['summary'], indent=2))
