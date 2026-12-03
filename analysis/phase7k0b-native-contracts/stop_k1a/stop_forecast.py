"""Unaccepted held-out stop/snap hypotheses derived after the crash diagnostic."""
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'crash_k1a'))
import crash_oracle as crash

SEED = 97162


def nearest_model():
    path = crash.ROOT / 'analysis/phase7k0-kit-contract/reference_models.py'
    spec = importlib.util.spec_from_file_location('stop_nearest_model', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.nearest


def forecast():
    old_seed = crash.SEED
    try:
        crash.SEED = SEED
        candidate = crash.forecast()
    finally:
        crash.SEED = old_seed
    terrain, nearest = crash.v9.terrain(), nearest_model()
    for row in candidate['cases']:
        stop_frame = row['expected']['first_crash_frame']
        if stop_frame is None:
            row['stop_expected'] = None
            continue
        frame = row['prefix_frames'][stop_frame]
        blocked = not terrain.grid.clear(frame['x'], frame['z'])
        point = nearest(terrain.grid, frame['x'], frame['z'], 100.) if blocked else dict(x=frame['x'], z=frame['z'])
        assert point is not None, 'unmodeled nearest-search failure'
        position = dict(**point, y=terrain.sample(point['x'], point['z']), r=0., o=0.)
        ended = any(r['speed'] == 6 for r in frame['full_records'])
        codes = [] if ended else ([(3, 0)] if blocked else []) + [(5, 4), (2, 0)]
        records = [dict(type=kind, speed=code, id=900001, guid=0, x1=point['x'], z1=point['z'],
                        x2=0., z2=0., x3=0., z3=0.) for kind, code in codes]
        row['stop_expected'] = dict(frame=stop_frame, obstacle=blocked, stop_return=True,
            cached_position=dict(x=frame['x'], z=frame['z'], y=terrain.sample(frame['x'], frame['z'])),
            after_stop=position, after_stop_own_source_records=records, final_position=position,
            final_own_source_records=records, nearest=point if blocked else None,
            nearest_obstacle=False if blocked else None, transport_return=True if blocked else None, transport_called=blocked,
            subsequent_frames=[dict(frame=k, position=position,
                own_source_records=records if k == stop_frame + 1 else []) for k in range(stop_frame + 1, 9)])
    candidate['dependencies'].update({p.relative_to(crash.ROOT).as_posix(): crash.sha(p) for p in (
        Path(__file__), crash.ROOT / 'analysis/phase7k0-kit-contract/reference_models.py')})
    candidate.update(classification='Unaccepted held-out GB candidate; not frozen or captured',
        prospective='Ordered collisions, stop/snap positions, per-call own-source records and subsequent frames',
        unknown='Per-call event attribution and held-out nearest behavior are unverified; no consumer approval',
        proposed_position_bounds=dict(xz=.000031, y=.000002), owner_approved=False)
    return candidate


if __name__ == '__main__':
    value = forecast()
    assert json.loads(json.dumps(value)) == value
    print(json.dumps(dict(seed=SEED, cases=len(value['cases']),
        collisions=sum(r['stop_expected'] is not None for r in value['cases']),
        blocked=sum(bool(r['stop_expected'] and r['stop_expected']['obstacle']) for r in value['cases']),
        dependencies=len(value['dependencies']), frozen=False, captured=False, owner_approved=False)))
