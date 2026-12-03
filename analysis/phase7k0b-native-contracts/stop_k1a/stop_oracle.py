"""Held-out diagnostic checker; no native acceptance or consumer approval."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stop_forecast as model
crash = model.crash
ROOT, v9 = crash.ROOT, crash.v9
sha, gate = crash.sha, crash.gate
FROZEN = HERE / 'stop_frozen_v1.json'
CAPTURE = HERE / 'private/session0/phase7k0-k1a-stop-diagnostic.json'


def forecast():
    value = model.forecast()
    files = [HERE / name for name in ('stop_oracle.py', 'stop_probe.py', 'build_stop.py',
                                      'device_session.py', 'test_stop_checker.py')]
    files.append(ROOT / 'server/combat_gateway/__init__.py')
    value['dependencies'].update({p.relative_to(ROOT).as_posix(): sha(p) for p in files})
    return value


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
        fields |= {'transport_called', 'cached_position', 'after_stop_records', 'after_stop_records_reread', 'after_transport', 'after_transport_records', 'stop_return', 'after_stop', 'final_position', 'post_records', 'obstacle', 'nearest', 'transport_return'}
        assert set(check['cached_position']) == {'x', 'y', 'z'}
        native_return(check['stop_return'])
        native_return(check['transport_return'])
        position_schema(check['after_stop'])
        position_schema(check['final_position'])
        records_schema(check['post_records'])
        records_schema(check['after_stop_records'])
        records_schema(check['after_stop_records_reread'])
        assert check['after_stop_records'] == check['after_stop_records_reread'], 'pool read altered records'
        assert type(check['transport_called']) is bool
        if not check['transport_called']:
            assert check['transport_return'] is None
            assert check['after_transport'] is None and check['after_transport_records'] is None
        else:
            position_schema(check['after_transport'])
            records_schema(check['after_transport_records'])
        assert type(check['obstacle']) is bool
        nearest_schema(check['nearest'])
        if not check['obstacle']:
            assert check['nearest'] is None and check['transport_return'] is None and not check['transport_called']
        elif check['nearest']:
            assert check['transport_called'] is True
            fields.add('nearest_obstacle')
            assert type(check['nearest_obstacle']) is bool
            if check['nearest_obstacle']:
                fields.add('nearest_again')
                nearest_schema(check['nearest_again'])
        else:
            assert check['transport_return'] is None and not check['transport_called']
    assert set(check) == fields, 'incomplete or unexpected crash observation'


def verify_build_binding():
    build = json.loads((HERE / 'build-stop-v1.json').read_text())
    assert build['native_sha256'] == v9.NATIVE and build['frozen_sha256'] == sha(FROZEN)
    assert build['source_probe_sha256'] == sha(HERE / 'stop_probe.py')
    private = HERE / 'private/session0'
    assert sha(private / 'observer.nxs') == build['overlay_sha256']
    staged = private / 'after/dev-phase5a/script/game_hall/__init__.nxs'
    assert sha(staged) == build['overlay_sha256'], 'staged overlay proof missing or changed'
    frozen = json.loads(FROZEN.read_text())
    source = (HERE / 'stop_probe.py').read_bytes().replace(b'__BUILDINGS__', repr(v9.buildings()).encode())
    source = source.replace(b'__FORCE_SPECS__', repr([r['input'] for r in frozen['cases']]).encode())
    source = source.replace(b'__FROZEN_SHA__', sha(FROZEN).encode())
    source = source.replace(b'__PROBE_SHA__', sha(HERE / 'stop_probe.py').encode())
    assert hashlib.sha256(source).hexdigest() == build['compiled_source_sha256']


def inspect(data, frozen):
    assert frozen == forecast(), 'frozen predictions or dependencies changed'
    verify_build_binding()
    finite_tree(data)
    assert data['native_sha256'] == v9.NATIVE and data['run_env'] == 0 and data['fps'] == 30
    assert data['version'] == 1 and data['repetitions'] == 2
    assert data['frozen_sha256'] == sha(FROZEN) and data['probe_source_sha256'] == sha(HERE / 'stop_probe.py')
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
            native_return(frame['update_return'])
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
        post = compare_stop(row, want)
        outcomes.append(dict(post_stop=post, id=want['input']['id'], mode=want['input']['mode'],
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
        all_stop_hypotheses_match=all(r['post_stop']['matches_proposed_bounds_and_events'] for r in outcomes),
        all_prefix_hypotheses_match=all(r['prefix_matches_prior_crash_free_bounds'] for r in outcomes),
        all_raw_lists_exact=all(r['raw_aggregate_hypothesis_exact'] for r in outcomes),
        all_identities_and_frames_exact=all(r['identities_and_frames_exact'] for r in outcomes),
        identical_repetitions=True, cases=outcomes, capture_sha256=sha(CAPTURE), frozen_sha256=sha(FROZEN),
        owner_approved=False)


def own(records):
    return [r for r in records['1'] if r['id'] == 900001]


def compare_stop(row, want):
    predicted = want['stop_expected']
    actual = next((f['crash'] for f in row['frames'] if f['crash'] and f['crash']['targets']), None)
    if predicted is None or actual is None:
        return dict(matches_proposed_bounds_and_events=predicted is None and actual is None,
                    expected_stop=predicted is not None, observed_stop=actual is not None)
    xz = y = records_xz = 0.
    exact = True
    def position(got, expected):
        nonlocal xz, y, exact
        xz = max(xz, *(abs(got[k] - expected[k]) for k in ('x', 'z')))
        y = max(y, abs(got['y'] - expected['y']))
        exact &= got['r'] == expected['r'] and got['o'] == expected['o']
    def records(got, expected):
        nonlocal records_xz, exact
        got = own(got)
        exact &= len(got) == len(expected)
        for a, b in zip(got, expected):
            for k in b:
                if k in ('x1', 'z1'):
                    records_xz = max(records_xz, abs(a[k] - b[k]))
                else:
                    exact &= a[k] == b[k]
    cached = dict(predicted['cached_position'], r=0., o=0.)
    position(dict(actual['cached_position'], r=0., o=0.), cached)
    position(actual['after_stop'], predicted['after_stop'])
    position(actual['final_position'], predicted['final_position'])
    records(actual['after_stop_records'], predicted['after_stop_own_source_records'])
    records(actual['post_records'], predicted['final_own_source_records'])
    if not predicted['transport_called']:
        exact &= actual['after_transport'] is None and actual['after_transport_records'] is None
    elif actual['after_transport'] is None:
        exact = False
    else:
        position(actual['after_transport'], predicted['final_position'])
        records(actual['after_transport_records'], predicted['final_own_source_records'])
    for key in ('stop_return', 'obstacle', 'transport_return', 'transport_called'):
        exact &= actual[key] == predicted[key]
    exact &= actual.get('nearest_obstacle') == predicted['nearest_obstacle']
    if predicted['nearest'] is None:
        exact &= actual['nearest'] is None
    elif not actual['nearest']:
        exact = False
    else:
        xz = max(xz, *(abs(actual['nearest'][k] - predicted['nearest'][k]) for k in ('x', 'z')))
    exact &= 'nearest_again' not in actual
    for frame in predicted['subsequent_frames']:
        got = row['frames'][frame['frame']]
        position(got['position'], frame['position'])
        records(got['records'], frame['own_source_records'])
        exact &= got['crash'] is None and got['active_after_callbacks'] is False
    bounds = {'xz': .000031, 'y': .000002}
    return dict(matches_proposed_bounds_and_events=bool(exact) and xz <= bounds['xz']
                and records_xz <= bounds['xz'] and y <= bounds['y'],
                other_fields_and_counts_exact=bool(exact), position_max_xz_residual=xz,
                position_max_y_residual=y, record_max_xz_residual=records_xz,
                stop_return=actual['stop_return'], transport_return=actual['transport_return'])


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
        out = HERE / 'stop_observations_v1.json'
        rendered = json.dumps(value, indent=2) + '\n'
        if args.mode == 'check':
            assert out.read_text() == rendered
        else:
            with out.open('x', encoding='utf-8') as f:
                f.write(rendered)
        print(json.dumps(dict(cases=len(value['cases']), identities_exact=value['all_identities_and_frames_exact'])))
