"""Adversarial evidence checks, independent of a device capture."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stop_oracle as oracle


class StopChecker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = oracle.forecast()
        terrain = oracle.v9.terrain()
        rows = []
        for repetition in (0, 1):
            for want in cls.frozen['cases']:
                checks = {r['frame']: r for r in want['expected']['checks']}
                stop = want['stop_expected']
                frames = []
                pool = lambda records: {'0': [], '1': deepcopy(records), '2': []}
                for p in want['prefix_frames']:
                    position = dict(x=p['x'], y=p['y'], z=p['z'], r=0., o=0.)
                    records = pool(p['full_records'])
                    if stop and p['frame'] > stop['frame']:
                        after = next(f for f in stop['subsequent_frames'] if f['frame'] == p['frame'])
                        position, records = deepcopy(after['position']), pool(after['own_source_records'])
                    check = None
                    if p['frame'] in checks:
                        c = checks[p['frame']]
                        check = dict(query=c['query'], raw=c['raw'], targets=c['targets'])
                        if c['targets']:
                            check.update(cached_position=dict(x=p['x'], y=terrain.sample(p['x'], p['z']), z=p['z']),
                                stop_return=stop['stop_return'], after_stop=deepcopy(stop['after_stop']),
                                final_position=deepcopy(stop['final_position']), obstacle=stop['obstacle'],
                                nearest=deepcopy(stop['nearest']), transport_return=stop['transport_return'], transport_called=stop['transport_called'],
                                after_stop_records=pool(stop['after_stop_own_source_records']),
                                after_stop_records_reread=pool(stop['after_stop_own_source_records']),
                                post_records=pool(stop['final_own_source_records']),
                                after_transport=deepcopy(stop['final_position']) if stop['transport_return'] is not None else None,
                                after_transport_records=pool(stop['final_own_source_records']) if stop['transport_return'] is not None else None)
                            if stop['nearest']:
                                check['nearest_obstacle'] = stop['nearest_obstacle']
                    frames.append(dict(frame=p['frame'], position=position, terrain_height=terrain.sample(position['x'], position['z']),
                        crash=check, records=records, update_return=None,
                        active_after_callbacks=not stop or p['frame'] < stop['frame']))
                x, y, z = want['base']['start']
                targets = {str(t[0]): dict(x=t[2], y=terrain.sample(t[2], t[3]), z=t[3], r=0., o=0.)
                           for t in want['input']['targets']}
                rows.append(dict(input=want['input'], repetition=repetition,
                    setup_returns=dict(create=True, sub_tile=True,
                        buildings=[dict(id=b['mapper']['id'], value=True) for b in oracle.v9.buildings()]),
                    returns=dict(add_source=dict(add=True, no_obstacle=None), translate=True,
                        targets={key: dict(add=True, no_obstacle=None) for key in targets}),
                    initial_position=dict(x=x, y=y, z=z, r=0., o=0.), target_positions=targets,
                    start_obstacle=False, resolved_destination=want['base']['resolved'], branch=want['base']['branch'], frames=frames))
        cls.data = dict(version=1, run_env=0, fps=30, repetitions=2, native_sha256=oracle.v9.NATIVE,
            frozen_sha256='synthetic', probe_source_sha256=oracle.sha(oracle.HERE / 'stop_probe.py'), errors=[], cases=rows)

    def inspect(self, data):
        real = oracle.sha
        with patch.object(oracle, 'forecast', return_value=self.frozen), patch.object(oracle, 'sha',
                side_effect=lambda p: 'synthetic' if p in (oracle.FROZEN, oracle.CAPTURE) else real(p)), \
                patch.object(oracle, 'verify_build_binding'):
            return oracle.inspect(data, self.frozen)

    def changed(self, mutate, mode='early'):
        data = deepcopy(self.data)
        index = next(i for i, r in enumerate(self.frozen['cases']) if r['input']['mode'] == mode)
        for i in (index, index + len(self.frozen['cases'])):
            mutate(data['cases'][i])
        return data

    def rejected(self, mutate, mode='early'):
        with self.assertRaises((AssertionError, KeyError, TypeError)):
            self.inspect(self.changed(mutate, mode))

    def hypothesis_fails(self, mutate, mode='early'):
        self.assertFalse(self.inspect(self.changed(mutate, mode))['all_stop_hypotheses_match'])

    def test_synthetic_complete_prediction(self):
        result = self.inspect(self.data)
        for key in ('all_stop_hypotheses_match', 'all_prefix_hypotheses_match', 'all_identities_and_frames_exact', 'all_raw_lists_exact'):
            self.assertTrue(result[key], key)

    def test_json_roundtrip_and_bound_imports(self):
        self.assertEqual(self.frozen, json.loads(json.dumps(self.frozen)))
        for name in ('stop_oracle.py', 'stop_probe.py', 'build_stop.py', 'device_session.py', 'test_stop_checker.py', 'stop_forecast.py'):
            path = oracle.HERE / name
            self.assertEqual(self.frozen['dependencies'][path.relative_to(oracle.ROOT).as_posix()], oracle.sha(path))

    def test_new_pool_fields_are_required(self):
        for name in ('after_stop_records', 'after_stop_records_reread', 'after_transport', 'after_transport_records', 'cached_position', 'transport_called'):
            self.rejected(lambda r: r['frames'][0]['crash'].pop(name))

    def test_destructive_pool_read_rejected(self):
        self.rejected(lambda r: r['frames'][0]['crash'].__setitem__('after_stop_records_reread', {'0': [], '1': [], '2': []}))

    def test_nonfinite_poststop_and_other_faction(self):
        self.rejected(lambda r: r['frames'][0]['crash']['after_stop'].__setitem__('x', float('nan')))
        self.rejected(lambda r: r['frames'][0]['crash']['after_stop_records'].__setitem__('2', [dict(
            r['frames'][0]['crash']['after_stop_records']['1'][0], x1=float('inf'))]))

    def test_false_native_stop_is_failed_hypothesis(self):
        self.hypothesis_fails(lambda r: r['frames'][0]['crash'].__setitem__('stop_return', False))

    def test_false_transport_is_failed_hypothesis(self):
        self.hypothesis_fails(lambda r: next(f['crash'] for f in r['frames'] if f['crash'] and f['crash']['targets']).__setitem__('transport_return', False), 'blocked-stop-diagnostic')

    def test_none_transport_return_keeps_per_call_snapshots(self):
        self.hypothesis_fails(lambda r: next(f['crash'] for f in r['frames'] if f['crash'] and f['crash']['targets']).__setitem__('transport_return', None), 'blocked-stop-diagnostic')
        self.rejected(lambda r: next(f['crash'] for f in r['frames'] if f['crash'] and f['crash']['targets']).__setitem__('after_transport_records', None), 'blocked-stop-diagnostic')

    def test_stop_position_and_cached_position_are_checked(self):
        self.hypothesis_fails(lambda r: r['frames'][0]['crash']['after_stop'].__setitem__('x', 0.))
        self.hypothesis_fails(lambda r: r['frames'][0]['crash']['cached_position'].__setitem__('y', 100.))

    def test_per_call_record_identity_order_and_count(self):
        for mutate in (lambda v: v.reverse(), lambda v: v.pop(), lambda v: v[0].__setitem__('guid', 10)):
            def change(row):
                check = row['frames'][0]['crash']
                mutate(check['after_stop_records']['1'])
                check['after_stop_records_reread'] = deepcopy(check['after_stop_records'])
            self.hypothesis_fails(change)

    def test_poststop_record_position_checked(self):
        def change(row):
            c = row['frames'][0]['crash']
            c['after_stop_records']['1'][0]['x1'] += .001
            c['after_stop_records_reread'] = deepcopy(c['after_stop_records'])
        self.hypothesis_fails(change)

    def test_all_subsequent_frames_checked(self):
        self.hypothesis_fails(lambda r: r['frames'][8]['position'].__setitem__('z', 0.))
        self.hypothesis_fails(lambda r: r['frames'][1]['records']['1'].pop())
        self.hypothesis_fails(lambda r: r['frames'][2]['records']['1'].append(deepcopy(r['frames'][1]['records']['1'][0])))

    def test_final_end_has_no_stop_records(self):
        self.hypothesis_fails(lambda r: next(f['crash'] for f in r['frames'] if f['crash'] and f['crash']['targets'])['post_records']['1'].append(dict(
            type=2, speed=0, id=900001, guid=0, x1=0., z1=0., x2=0., z2=0., x3=0., z3=0.)), 'final-update')

    def test_missing_update_return_and_malformed_pool_rejected(self):
        self.rejected(lambda r: r['frames'][0].pop('update_return'))
        self.rejected(lambda r: r['frames'][0]['crash']['post_records'].__setitem__('1', None))

    def test_missing_frame_and_mismatched_repeat_rejected(self):
        self.rejected(lambda r: r['frames'].pop())
        data = deepcopy(self.data)
        data['cases'][-1]['frames'][-1]['position']['x'] += 1
        with self.assertRaises(AssertionError):
            self.inspect(data)

    def test_wrong_frozen_and_probe_binding_rejected(self):
        for key in ('frozen_sha256', 'probe_source_sha256'):
            data = deepcopy(self.data)
            data[key] = 'wrong'
            with self.assertRaises(AssertionError):
                self.inspect(data)

    def test_unregistered_or_wrong_selection(self):
        self.rejected(lambda r: r['frames'][0]['crash']['raw'].append(999999999))
        def reorder(row):
            c = row['frames'][0]['crash']
            c['raw'] = [900102 if gid == 900101 else 900101 for gid in c['raw']]
            c['targets'] = [900102 if gid == 900101 else 900101 for gid in c['targets']]
        result = self.inspect(self.changed(reorder, 'multiple'))
        self.assertFalse(result['all_identities_and_frames_exact'])

    def test_build_binding_staged_overlay_and_compiled_payload(self):
        with tempfile.TemporaryDirectory(dir=oracle.HERE / 'private') as tmp:
            here = Path(tmp)
            private = here / 'private/session0'
            staged = private / 'after/dev-phase5a/script/game_hall/__init__.nxs'
            staged.parent.mkdir(parents=True)
            staged.write_bytes(b'overlay')
            (private / 'observer.nxs').write_bytes(b'overlay')
            probe = here / 'stop_probe.py'
            probe.write_bytes((oracle.HERE / 'stop_probe.py').read_bytes())
            frozen = here / 'stop_frozen_v1.json'
            frozen.write_text(json.dumps(self.frozen))
            source = probe.read_bytes().replace(b'__BUILDINGS__', repr(oracle.v9.buildings()).encode())
            source = source.replace(b'__FORCE_SPECS__', repr([r['input'] for r in self.frozen['cases']]).encode())
            source = source.replace(b'__FROZEN_SHA__', oracle.sha(frozen).encode()).replace(b'__PROBE_SHA__', oracle.sha(probe).encode())
            build = dict(native_sha256=oracle.v9.NATIVE, frozen_sha256=oracle.sha(frozen), source_probe_sha256=oracle.sha(probe),
                overlay_sha256=oracle.sha(staged), compiled_source_sha256=oracle.hashlib.sha256(source).hexdigest())
            record = here / 'build-stop-v1.json'
            record.write_text(json.dumps(build))
            with patch.object(oracle, 'HERE', here), patch.object(oracle, 'FROZEN', frozen):
                oracle.verify_build_binding()
                staged.write_bytes(b'changed')
                with self.assertRaises(AssertionError):
                    oracle.verify_build_binding()
                staged.write_bytes(b'overlay')
                build['compiled_source_sha256'] = 'wrong'
                record.write_text(json.dumps(build))
                with self.assertRaises(AssertionError):
                    oracle.verify_build_binding()


if __name__ == '__main__':
    unittest.main()
