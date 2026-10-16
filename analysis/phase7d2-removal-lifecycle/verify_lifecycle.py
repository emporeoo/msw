"""Verify the 7D-2 native lifecycle probe and compare it with the server mapper.

Cure (MAP_CURE 4999): every registration/removal must change zero cells in both
factions and layers, duplicate add / repeat remove must be rejected, a radius-2
positive control must change cells, and movement across each cure position must be
identical with cures present or absent and equal to the server static mapper.

Mutation without InitUnitTrace (building 27, mechanism only): replays each case in
the server model in two modes and records exact error (tolerance 0):
  production — StaticMapper resets its cached trace on the next step after any
               grid revision (current server semantics);
  no_reset   — the cached trace survives mutations (native removal semantics per
               ARM64: RemoveBuilding/AddBuilding never reach the per-unit reset
               0xa6be78, which only InitUnitTrace calls).
Usage: python verify_lifecycle.py
"""
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.combat_gateway.collision import StaticMapper  # noqa: E402
from server.combat_gateway.dynamic_obstacles import DynamicMapperAssets  # noqa: E402

MAPS = OUT.parent / 'phase7d1-dynamic-collision/private/maps'
NATIVE = OUT / 'private/client0/phase7d2-lifecycle.json'


def dt(i):
    return (i + 1) * 1000 // 15 - i * 1000 // 15


def errors(expected, actual, last=None):
    worst, first = 0.0, None
    for i, (e, a) in enumerate(zip(expected, actual)):
        err = math.hypot(a[0] - e['x'], a[1] - e['z'])
        worst = max(worst, err)
        if err and first is None:
            first = dict(frame=i, native=[e['x'], e['z']], server=list(a))
        if err and last is not None:
            last[0] = i
    return worst, first


def replay(assets, case, mode):
    world = assets.world
    world.remove(27)
    if case['initial'] == 'present':
        world.add(27)
    grid = assets.grid(case['faction'], 0)
    mover = StaticMapper(grid, *case['start'], case['speed'])
    observer = None
    if case.get('observer'):
        o = case['observer']
        observer = StaticMapper(grid, *o['start'], o['speed'])
    mutations = {m['frame']: m['operation'] for m in case['mutations']}
    path, seen = [], []
    for i in range(case['frames']):
        if i in mutations:
            (world.remove if mutations[i] == 'remove' else world.add)(27)
            if mode == 'no_reset':
                for m in (mover, observer):
                    if m:
                        m.grid_revision = grid.revision
        if i >= case.get('move_from', 0):
            mover.step(case['angle'], dt(i))
        path.append((mover.x, mover.z))
        if observer:
            observer.step(case['observer']['angle'], dt(i))
            seen.append((observer.x, observer.z))
    world.remove(27)
    world.add(27)
    return path, seen


if __name__ == '__main__':
    native = json.loads(NATIVE.read_text())
    inputs = json.loads((OUT / 'lifecycle_probe_inputs.json').read_text())
    assert not native['errors'], native['errors']
    assets = DynamicMapperAssets(MAPS)
    report = dict(native_sha256='63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f',
                  tolerance=0, run_env='RUN_ENV_SERVER (exact client native)')
    cure_rows = []
    for row in native['cure']:
        zero = all(not v for key in ('add_changed', 'disable_changed', 'remove_changed') for v in row[key].values())
        cure_rows.append(dict(id=row['id'], tower_id=row['tower_id'], add_return=row['add_return'],
            duplicate_add_return=row['duplicate_add_return'], remove_return=row['remove_return'],
            remove_again_return=row['remove_again_return'], disable_return=row['disable_return'],
            registered=isinstance(row['registered_info'], dict), info_after_remove=row['info_after_remove'],
            window_cells_per_mask=row['window_cells'], zero_cell_change=zero,
            changed=dict(add=row['add_changed'], disable=row['disable_changed'], remove=row['remove_changed'])))
    report['cures'] = cure_rows
    report['cures_all'] = native['cure_all']
    report['positive_control'] = native['control']
    assert len(cure_rows) == 6 and [c['id'] for c in cure_rows] == [c['mapper']['id'] for c in inputs['cures']]
    report['cure_invariants'] = dict(
        all_add_true=all(c['add_return'] is True for c in cure_rows),
        all_duplicate_rejected=all(c['duplicate_add_return'] is False for c in cure_rows),
        all_remove_true=all(c['remove_return'] is True for c in cure_rows),
        all_repeat_remove_rejected=all(c['remove_again_return'] is False for c in cure_rows),
        all_zero_cells=all(c['zero_cell_change'] for c in cure_rows),
        all_six_zero_full_map=not any(native['cure_all']['added_changed'].values())
            and not any(native['cure_all']['removed_changed'].values()),
        control_changes_cells=sum(native['control']['add_changed'].values()) > 0,
        control_remove_restores=not any(native['control']['remove_changed'].values()))
    pairs, server_movement = {}, []
    for row in native['movement']:
        case = row['case']
        assert 'error' not in row, row
        pairs.setdefault(case['name'].rsplit('-', 1)[0], {})[case['state']] = row['positions']
        mapper = StaticMapper(assets.grid(case['faction'], 0), *case['start'], case['speed'])
        path = []
        for i in range(case['frames']):
            mapper.step(case['angle'], dt(i))
            path.append((mapper.x, mapper.z))
        worst, first = errors(row['positions'], path)
        server_movement.append(dict(name=case['name'], maximum_error=worst, first_mismatch=first))
    report['cure_movement'] = dict(cases=len(native['movement']),
        positions=sum(len(r['positions']) for r in native['movement']),
        native_present_equals_absent=all(v['present'] == v['absent'] for v in pairs.values()),
        pairs=len(pairs), server_maximum_error=max(r['maximum_error'] for r in server_movement),
        server_failed_cases=[r for r in server_movement if r['maximum_error']])
    mutation = []
    for row in native['mutation']:
        case = row['case']
        if 'error' in row:
            mutation.append(dict(name=case['name'], native_error=row['error']))
            continue
        entry = dict(name=case['name'], kind=case['kind'], faction=case['faction'], speed=case['speed'],
                     mutation_returns=row['mutation_returns'], native_trace_resets=row['trace_resets'])
        for mode in ('production', 'no_reset'):
            path, seen = replay(assets, case, mode)
            last = [None]
            worst, first = errors(row['positions'], path, last)
            entry[mode] = dict(maximum_error=worst, first_mismatch=first, last_mismatch_frame=last[0],
                               positions=len(path))
            if seen:
                oworst, ofirst = errors(row['observer_positions'], seen)
                entry[mode]['observer_maximum_error'] = oworst
                entry[mode]['observer_first_mismatch'] = ofirst
        mutation.append(entry)
    observer_pairs = {}
    for row in native['mutation']:
        if row['case']['kind'] == 'observer':
            key = row['case']['name'].rsplit('-', 1)[0]
            observer_pairs.setdefault(key, {})[row['case']['name'].rsplit('-', 1)[1]] = row['observer_positions']
    kinds = sorted({m['kind'] for m in mutation if 'kind' in m})
    summary = {}
    for kind in kinds:
        rows = [m for m in mutation if m.get('kind') == kind]
        summary[kind] = dict(cases=len(rows),
            production_exact=sum(not m['production']['maximum_error'] for m in rows),
            no_reset_exact=sum(not m['no_reset']['maximum_error'] for m in rows),
            production_max_error=max(m['production']['maximum_error'] for m in rows),
            no_reset_max_error=max(m['no_reset']['maximum_error'] for m in rows),
            no_reset_mismatch_frames=sorted({(m['no_reset']['first_mismatch'] or {}).get('frame') for m in rows} - {None}),
            no_reset_last_mismatch_frames=sorted({m['no_reset']['last_mismatch_frame'] for m in rows} - {None}))
    report['mutation_without_trace_reset'] = dict(cases=len(mutation),
        positions=sum(len(r.get('positions', [])) for r in native['mutation']),
        native_errors=[m for m in mutation if 'native_error' in m], by_kind=summary,
        native_observer_unaffected=all(v['mutated'] == v['control'] for v in observer_pairs.values()),
        cases_detail=mutation)
    (OUT / 'native_lifecycle_validation.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(cure_invariants=report['cure_invariants'],
        cure_movement={k: v for k, v in report['cure_movement'].items() if k != 'server_failed_cases'},
        mutation=summary, observer_unaffected=report['mutation_without_trace_reset']['native_observer_unaffected']), indent=1))
