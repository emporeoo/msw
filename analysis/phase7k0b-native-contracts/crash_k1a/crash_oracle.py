"""Prospective diagnostic for source spl2 sweep/StopMove/snap composition."""
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NATIVE_DIR = HERE.parent
sys.path[:0] = [str(ROOT), str(NATIVE_DIR), str(ROOT / 'analysis/phase7k1a-shared-core')]
import domain_sweep_v9 as v9
import force_rate_v14 as rate
import selection_model_v8 as spatial
import selection_shapes_v9 as shapes
from server.combat_gateway.collision import f32
from speed_source_k1a import source_module, text as source_text
from extract_core_data import clean

FROZEN = HERE / 'crash_frozen_v2.json'
CAPTURE = HERE / 'private/session0/phase7k0-k1a-crash-diagnostic.json'
SEED = 97161


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def gate():
    assert sha(ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so') == v9.NATIVE


def query(previous, current):
    dx, dz = f32(current[0] - previous[0]), f32(current[1] - previous[1])
    length = f32(math.sqrt(f32(f32(dx * dx) + f32(dz * dz))))
    if not length:
        return None
    ux, uz = f32(dx / length), f32(dz / length)
    extended = length + 15.
    center = [f32(previous[0] + f32(f32(ux * f32(extended)) * .5)),
              f32(previous[1] + f32(f32(uz * f32(extended)) * .5))]
    return [*center, f32(extended * .5), 10., f32(math.atan2(uz, ux))]


def sweep(spec, base, terrain):
    world = spatial.World()
    for row in v9.buildings():
        b = row['mapper']
        world.add_building(b['id'], b['x'], b['z'], b['model_radius'])
    world.add_unit(900001, *spec['start'])
    for guid, faction, x, z in spec['targets']:
        world.add_unit(guid, x, z)
    hostile = {r[0] for r in spec['targets'] if r[1] == 2}
    hostile_buildings = {r['mapper']['id'] for r in v9.buildings() if r['mapper']['faction'] == 2}
    previous, checks, crash = base['start'][::2], [], None
    for frame in rate.substeps(base):
        pos = frame['x'], frame['z']
        world.update({900001: pos})
        args = query(previous, pos)
        if args is None:
            continue
        raw = shapes.aggregate(world, 'rectangle', *args, hostile, hostile_buildings)
        selected = [guid for guid in raw if guid in hostile]
        checks.append(dict(frame=frame['frame'], query=args, raw=raw, targets=selected,
                           center_clear=terrain.grid.clear(args[0], args[1]),
                           source_clear=terrain.grid.clear(*pos)))
        previous = pos
        if selected:
            crash = frame['frame']
            break
    return dict(checks=checks, first_crash_frame=crash)


def target(start, end, along, lateral, guid=900101, faction=2):
    dx, dz = end[0] - start[0], end[2] - start[1]
    length = math.hypot(dx, dz)
    ux, uz = dx / length, dz / length
    return [guid, faction, f32(start[0] + ux * along - uz * lateral),
            f32(start[1] + uz * along + ux * lateral)]


def candidate(rng, terrain, index, distance=64.):
    start = v9.clear_point(rng, terrain.grid)
    return dict(id='crash-%02d' % index, kind='force', start=start,
                heading=round(rng.uniform(-math.pi, math.pi), 6), distance=distance,
                source_spell=100121, speed_rate=.5, target_pos_offset=150., time_ms=400, yard_to_meter=.1)


def specifications():
    terrain, rng, rows = v9.terrain(), random.Random(SEED), []
    for mode in ('early', 'late', 'final-update', 'miss-lateral', 'friendly', 'multiple'):
        count = 0
        for _ in range(2000):
            spec = candidate(rng, terrain, len(rows))
            base = rate.model.forecast(spec, terrain)
            if base['resolved'] != base['requested']:
                continue
            params = {'early': (12, 0), 'late': (52, 0), 'final-update': (84.3, 0),
                      'miss-lateral': (30, 16.5), 'friendly': (12, 0), 'multiple': (8, -1)}[mode]
            spec['targets'] = [target(spec['start'], base['resolved'], *params,
                                      faction=1 if mode == 'friendly' else 2)]
            if mode == 'multiple':
                spec['targets'].append(target(spec['start'], base['resolved'], 12, 1, guid=900102))
            if not all(terrain.grid.clear(row[2], row[3]) for row in spec['targets']):
                continue
            expected = sweep(spec, base, terrain)
            if not all(c['source_clear'] and c['center_clear'] for c in expected['checks']):
                continue
            crash = expected['first_crash_frame']
            if mode in ('miss-lateral', 'friendly') and crash is not None:
                continue
            if mode not in ('miss-lateral', 'friendly') and crash is None:
                continue
            if mode == 'final-update' and crash != 6:
                continue
            spec['mode'] = mode
            rows.append(spec)
            count += 1
            if count == 4:
                break
        assert count == 4, mode
    count = 0
    for _ in range(4000):
        spec = candidate(rng, terrain, len(rows), round(rng.uniform(32, 64), 3))
        base = rate.model.forecast(spec, terrain)
        frames = rate.substeps(base)
        blocked = [r for r in frames[:7] if not terrain.grid.clear(r['x'], r['z'])]
        chosen = None
        for frame in blocked:
            along = math.hypot(frame['x'] - base['start'][0], frame['z'] - base['start'][2])
            for ahead in (18., 12., 6., 0.):
                for lateral in (-14., 14., -8., 8., 0.):
                    spec['targets'] = [target(spec['start'], base['resolved'], along + ahead, lateral)]
                    if not terrain.grid.clear(*spec['targets'][0][2:]):
                        continue
                    predicted = sweep(spec, base, terrain)
                    if predicted['first_crash_frame'] == frame['frame']:
                        chosen = dict(spec)
                        break
                if chosen:
                    break
            if chosen:
                break
        if chosen:
            chosen['mode'] = 'blocked-stop-diagnostic'
            rows.append(chosen)
            count += 1
            if count == 4:
                break
    assert count == 4, 'four blocked-stop diagnostics required'
    return rows


def source_contract():
    source = source_module()
    result = {}
    for virtual, names in {
        'gcore/entities/force_move.py': {'GetCrashUnit', 'Release_ForceMove'},
        'gcore/systems/move_system.py': {'UpdateAIMovement4Server', 'SyncMapperPosForUnit', 'GetMovementInfo',
                                        'UpdateMovementInfo4Server', 'StopForceMove', 'StopForceMoveImpl'},
        'gcore/action/move_action.py': {'mapperEventCallbackCore', 'Action_Teleport'},
        'gcore/components/move_comp.py': {'moveSetMapperPosition'},
        'gcore/spells/meiguoduizhang_spl2.py': {'_OnForceMoveCrashCb'},
        'gcore/systems/select_system.py': {'SelectByRectangle', 'FilterSelectTargetList'},
        'gcore/notifys/move_notify.py': {'PreNotify'},
    }.items():
        path, tier = source.view.resolve(virtual)
        body = source_text(source, virtual)
        lines = body.splitlines()
        tree = ast.parse(source.parsable(body))
        nodes = ([n for c in ast.walk(tree) if isinstance(c, ast.ClassDef) and c.name == 'NotifyStopForceMove'
                  for n in c.body] if virtual == 'gcore/notifys/move_notify.py' else ast.walk(tree))
        functions = [[n.name, hashlib.sha256('\n'.join(lines[n.lineno-1:n.end_lineno]).encode()).hexdigest()]
                     for n in nodes
                     if isinstance(n, ast.FunctionDef) and n.name in names]
        assert names <= {n for n, _ in functions}, virtual
        result[virtual] = dict(sha256=sha(path), tier=tier, functions=functions)
    spell = clean(source.merged('SpellProto')[100121])
    assert spell['select'] == dict(faction=1, unable_type=[6])
    assert spell['force_move'][0]['width'] == 20 and spell['force_move'][0]['length'] == 15
    return dict(functions=result, spell=dict(id=100121, select=spell['select'], force_move=spell['force_move']),
                source_pins=source.PINS)


def forecast():
    gate()
    terrain = v9.terrain()
    rows = []
    for spec in specifications():
        base = rate.model.forecast(spec, terrain)
        prefix = rate.substeps(base)
        for frame in prefix:
            elapsed = (frame['frame'] + 1) * 1000 // 15
            e = base['expression']
            t = min(elapsed // 33 * 33 / 1000., e['duration'])
            height = terrain.sample(frame['x'], frame['z'])
            vertical = e['height_speed'] * t + (e['height_acc'] * .5 - 1 / 10000.) * t * t
            frame['y'] = height if elapsed // 33 * 33 / 1000. >= e['duration'] else max(
                height, f32(base['start'][1] + vertical))
            frame['full_records'] = [dict(type=5, speed=r['code'], id=900001, guid=0,
                x1=r['x'], z1=r['z'], x2=0., z2=0., x3=0., z3=0.) for r in frame['records']]
        rows.append(dict(input=spec, expected=sweep(spec, base, terrain), base=base,
                         prefix_frames=prefix))
    dependencies = v9.dependencies()
    tooling = [ROOT / name for name in (
        'tools/msw_marshal27.py', 'tools/msw_rotor.py', 'tools/msw_script_decoder.py', 'tools/msw_normalize.py',
        'tools/msw_opcode_map.json', 'analysis/phase7k1a-shared-core/speed_source_k1a.py',
        'analysis/phase7k1a-shared-core/extract_core_data.py', 'analysis/phase7k0-kit-contract/source.py',
        'analysis/phase7k0-kit-contract/source_lock.json', 'analysis/phase7k0-kit-contract/phase.py')]
    tooling.extend(sorted((ROOT / 'dev-overrides/src').glob('*.py')))
    dependencies.update({p.relative_to(ROOT).as_posix(): sha(p) for p in (
        Path(__file__), HERE / 'crash_probe.py', HERE / 'build_crash.py', HERE / 'device_session.py',
        NATIVE_DIR / 'force_rate_v14.py', ROOT / 'analysis/phase7k0-kit-contract/live/device_session.py',
        ROOT / 'analysis/phase7d2-removal-lifecycle/device_probe.py', ROOT / 'dev-overrides/prepare.py',
        ROOT / 'dev-overrides/build_nxs.py', *tooling)})
    return dict(seed=SEED, native_sha256=v9.NATIVE, cases=rows, dependencies=dependencies,
                source_contract=source_contract(), classification='Diagnostic, no new acceptance criterion',
                prospective='Exact selected identities and first crash frame; source vector query arithmetic is a hypothesis',
                unknown='StopMove return/post-stop position/events and blocked-stop snap require measurement; no contract approval',
                owner_approved=False)


def finite_tree(value):
    if isinstance(value, dict):
        for item in value.values():
            finite_tree(item)
    elif isinstance(value, list):
        for item in value:
            finite_tree(item)
    elif type(value) in (int, float):
        assert math.isfinite(value), 'nonfinite native field'
    else:
        assert value is None or type(value) in (str, bool), 'non-JSON native field'


def position_schema(value):
    assert isinstance(value, dict) and set(value) == {'x', 'y', 'z', 'r', 'o'}
    assert all(type(v) in (int, float) and math.isfinite(v) for v in value.values())


def records_schema(value):
    fields = {'type', 'speed', 'id', 'guid', 'x1', 'z1', 'x2', 'z2', 'x3', 'z3'}
    assert isinstance(value, dict) and set(value) == {'0', '1', '2'}
    for rows in value.values():
        assert isinstance(rows, list), 'movement container must be a list'
        for row in rows:
            assert isinstance(row, dict) and set(row) == fields, 'movement record shape'
            assert all(type(v) in (int, float) and math.isfinite(v) for v in row.values())


def native_return(value):
    assert value is None or type(value) in (bool, int, float), 'native return type'


def nearest_schema(value):
    if value is None or value is False:
        return
    assert isinstance(value, dict) and {'x', 'z'} <= set(value), 'nearest point shape'
    assert all(type(v) in (int, float) for v in value.values()), 'nearest point coordinates'


def crash_schema(check, hostile, registered):
    assert isinstance(check, dict) and isinstance(check['query'], list) and len(check['query']) == 5
    assert all(type(v) in (int, float) for v in check['query'])
    for key in ('raw', 'targets'):
        assert isinstance(check[key], list) and all(type(guid) is int for guid in check[key])
        assert len(check[key]) == len(set(check[key]))
    assert set(check['raw']) <= registered, 'unregistered Aggregate identity'
    assert check['targets'] == [guid for guid in check['raw'] if guid in hostile], 'raw/filtered selection mismatch'
    fields = {'query', 'raw', 'targets'}
    if check['targets']:
        fields |= {'stop_return', 'after_stop', 'final_position', 'post_records', 'obstacle', 'nearest', 'transport_return'}
        native_return(check['stop_return'])
        native_return(check['transport_return'])
        position_schema(check['after_stop'])
        position_schema(check['final_position'])
        records_schema(check['post_records'])
        assert type(check['obstacle']) is bool
        nearest_schema(check['nearest'])
        if not check['obstacle']:
            assert check['nearest'] is None and check['transport_return'] is None
        elif check['nearest']:
            fields.add('nearest_obstacle')
            assert type(check['nearest_obstacle']) is bool
            if check['nearest_obstacle']:
                fields.add('nearest_again')
                nearest_schema(check['nearest_again'])
        else:
            assert check['transport_return'] is None
    assert set(check) == fields, 'incomplete or unexpected crash observation'


def verify_build_binding():
    build = json.loads((HERE / 'build-crash-v1.json').read_text())
    assert build['native_sha256'] == v9.NATIVE and build['frozen_sha256'] == sha(FROZEN)
    assert build['source_probe_sha256'] == sha(HERE / 'crash_probe.py')
    private = HERE / 'private/session0'
    assert sha(private / 'observer.nxs') == build['overlay_sha256']
    staged = private / 'after/dev-phase5a/script/game_hall/__init__.nxs'
    assert sha(staged) == build['overlay_sha256'], 'staged overlay proof missing or changed'
    frozen = json.loads(FROZEN.read_text())
    source = (HERE / 'crash_probe.py').read_bytes().replace(b'__BUILDINGS__', repr(v9.buildings()).encode())
    source = source.replace(b'__FORCE_SPECS__', repr([r['input'] for r in frozen['cases']]).encode())
    source = source.replace(b'__FROZEN_SHA__', sha(FROZEN).encode())
    source = source.replace(b'__PROBE_SHA__', sha(HERE / 'crash_probe.py').encode())
    assert hashlib.sha256(source).hexdigest() == build['compiled_source_sha256']


def inspect(data, frozen):
    assert frozen == forecast(), 'frozen predictions or dependencies changed'
    verify_build_binding()
    finite_tree(data)
    assert data['native_sha256'] == v9.NATIVE and data['run_env'] == 0 and data['fps'] == 30
    assert data['version'] == 1 and data['repetitions'] == 2
    assert data['frozen_sha256'] == sha(FROZEN) and data['probe_source_sha256'] == sha(HERE / 'crash_probe.py')
    assert not data['errors'], 'native probe errors'
    count = len(frozen['cases'])
    assert len(data['cases']) == count * 2
    outcomes = []
    for index, want in enumerate(frozen['cases']):
        row, again = data['cases'][index], data['cases'][index + count]
        strip = lambda r: {k: v for k, v in r.items() if k != 'repetition'}
        assert row['repetition'] == 0 and again['repetition'] == 1 and strip(row) == strip(again)
        assert row['input'] == want['input'] and len(row['frames']) == 9
        setup = row['setup_returns']
        assert set(setup) == {'create', 'sub_tile', 'buildings'} and setup['create'] is True
        native_return(setup['sub_tile'])
        assert isinstance(setup['buildings'], list) and len(setup['buildings']) == 42
        for got, building in zip(setup['buildings'], v9.buildings()):
            assert set(got) == {'id', 'value'} and got['id'] == building['mapper']['id']
            native_return(got['value'])
        assert set(row['returns']) == {'add_source', 'targets', 'translate'}
        assert row['returns']['add_source']['add'] is True and row['returns']['translate'] is True
        assert set(row['returns']['add_source']) == {'add', 'no_obstacle'}
        assert set(row['returns']['targets']) == {str(r[0]) for r in want['input']['targets']}
        assert all(r['add'] is True for r in row['returns']['targets'].values())
        assert all(set(r) == {'add', 'no_obstacle'} for r in row['returns']['targets'].values())
        for returned in [row['returns']['add_source'], *row['returns']['targets'].values()]:
            native_return(returned['no_obstacle'])
        assert row['start_obstacle'] is False
        assert row['resolved_destination'] == want['base']['resolved'] and row['branch'] == want['base']['branch']
        position_schema(row['initial_position'])
        assert row['initial_position'] == dict(x=want['base']['start'][0], y=want['base']['start'][1],
                                             z=want['base']['start'][2], r=0., o=0.)
        assert set(row['target_positions']) == {str(r[0]) for r in want['input']['targets']}
        for guid, _, x, z in want['input']['targets']:
            target_pos = row['target_positions'][str(guid)]
            position_schema(target_pos)
            assert target_pos['x'] == x and target_pos['z'] == z
        hostile = {r[0] for r in want['input']['targets'] if r[1] == 2}
        registered = {900001, *(r[0] for r in want['input']['targets']), *(r['mapper']['id'] for r in v9.buildings())}
        for frame_index, frame in enumerate(row['frames']):
            assert type(frame['frame']) is int and frame['frame'] == frame_index
            position_schema(frame['position'])
            records_schema(frame['records'])
            assert type(frame['terrain_height']) in (int, float)
            assert type(frame['active_after_callbacks']) is bool
            check = frame['crash']
            if check is not None:
                crash_schema(check, hostile, registered)
        checks = [dict(frame=f['frame'], **f['crash']) for f in row['frames'] if f['crash'] is not None]
        crash = next((r['frame'] for r in checks if r['targets']), None)
        expected = want['expected']['checks']
        match = len(checks) == len(expected) and all(
            r['frame'] == p['frame'] and r['targets'] == p['targets'] for r, p in zip(checks, expected))
        raw_match = len(checks) == len(expected) and all(r['raw'] == p['raw'] for r, p in zip(checks, expected))
        q_error = max((abs(a - b) for r, p in zip(checks, expected)
                       for a, b in zip(r['query'], p['query'])), default=0)
        stop = next((r for r in checks if r['targets']), None)
        xz = y = trans = 0.
        fields_exact = True
        for actual, predicted in zip(row['frames'], want['prefix_frames']):
            if crash is not None and actual['frame'] > crash:
                break
            xz = max(xz, *(abs(actual['position'][a] - predicted[a]) for a in ('x', 'z')))
            y = max(y, abs(actual['position']['y'] - predicted['y']))
            own = [r for r in actual['records']['1'] if r['id'] == 900001 and r['type'] == 5]
            fields_exact &= len(own) == len(predicted['full_records'])
            for got, want_record in zip(own, predicted['full_records']):
                for field in want_record:
                    if field in ('x1', 'z1'):
                        trans = max(trans, abs(got[field] - want_record[field]))
                    else:
                        fields_exact &= got[field] == want_record[field]
        outcomes.append(dict(id=want['input']['id'], mode=want['input']['mode'],
            first_crash_frame=crash, expected_first_crash_frame=want['expected']['first_crash_frame'],
            identities_and_frames_exact=match, query_max_residual=q_error,
            raw_aggregate_hypothesis_exact=raw_match, setup_returns=setup,
            source_configuration_return=row['returns']['add_source'],
            target_configuration_returns=row['returns']['targets'],
            stop_observation=stop, prefix_position_max_xz_residual=xz, prefix_position_max_y_residual=y,
            prefix_trans_position_max_residual=trans, prefix_other_fields_and_counts_exact=bool(fields_exact),
            prefix_matches_prior_crash_free_bounds=xz <= .000031 and y <= .000002 and trans <= .000031
                                                   and bool(fields_exact)))
    return dict(classification='Diagnostic observations, not accepted crash contract',
        all_identities_and_frames_exact=all(r['identities_and_frames_exact'] for r in outcomes),
        identical_repetitions=True, cases=outcomes, capture_sha256=sha(CAPTURE), frozen_sha256=sha(FROZEN),
        owner_approved=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('preview', 'freeze', 'inspect', 'check'))
    args = parser.parse_args()
    if args.mode in ('preview', 'freeze'):
        value = forecast()
        if args.mode == 'freeze':
            assert not CAPTURE.exists()
            with FROZEN.open('x', encoding='utf-8') as f:
                f.write(json.dumps(value, indent=2) + '\n')
        print(json.dumps(dict(cases=len(value['cases']), modes={m: sum(r['input']['mode'] == m for r in value['cases'])
                         for m in sorted({r['input']['mode'] for r in value['cases']})})))
    else:
        value = inspect(json.loads(CAPTURE.read_text()), json.loads(FROZEN.read_text()))
        out = HERE / 'crash_observations_v1.json'
        rendered = json.dumps(value, indent=2) + '\n'
        if args.mode == 'check':
            assert out.read_text() == rendered
        else:
            with out.open('x', encoding='utf-8') as f:
                f.write(rendered)
        print(json.dumps(dict(cases=len(value['cases']), identities_exact=value['all_identities_and_frames_exact'])))
