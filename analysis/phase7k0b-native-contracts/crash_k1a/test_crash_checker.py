"""Reject malformed or nonfinite diagnostic evidence before computing residuals."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crash_oracle as oracle


class CrashChecker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = oracle.forecast()
        rows = []
        for repetition in (0, 1):
            for want in cls.frozen['cases']:
                checks = {r['frame']: r for r in want['expected']['checks']}
                frames = []
                crash = want['expected']['first_crash_frame']
                for p in want['prefix_frames']:
                    pos = dict(x=p['x'], y=p['y'], z=p['z'], r=0., o=0.)
                    check = None
                    if p['frame'] in checks:
                        c = checks[p['frame']]
                        check = dict(query=c['query'], raw=c['raw'], targets=c['targets'])
                        if c['targets']:
                            check.update(stop_return=None, after_stop=pos, final_position=pos,
                                         obstacle=False, nearest=None, transport_return=None,
                                         post_records={'0': [], '1': [], '2': []})
                    frames.append(dict(frame=p['frame'], position=pos, terrain_height=p['y'], crash=check,
                        records={'0': [], '1': deepcopy(p['full_records']), '2': []},
                        active_after_callbacks=crash is None or p['frame'] < crash))
                x, y, z = want['base']['start']
                targets = {str(r[0]): dict(x=r[2], y=0., z=r[3], r=0., o=0.) for r in want['input']['targets']}
                rows.append(dict(input=want['input'], repetition=repetition,
                    setup_returns=dict(create=True, sub_tile=True, buildings=[dict(id=b['mapper']['id'], value=True)
                                       for b in oracle.v9.buildings()]),
                    returns=dict(add_source=dict(add=True, no_obstacle=None), translate=True,
                                 targets={key: dict(add=True, no_obstacle=None) for key in targets}),
                    initial_position=dict(x=x, y=y, z=z, r=0., o=0.), target_positions=targets,
                    start_obstacle=False, resolved_destination=want['base']['resolved'],
                    branch=want['base']['branch'], frames=frames))
        cls.data = dict(version=1, run_env=0, fps=30, repetitions=2, native_sha256=oracle.v9.NATIVE,
                        frozen_sha256='synthetic', probe_source_sha256=oracle.sha(oracle.HERE / 'crash_probe.py'),
                        errors=[], cases=rows)

    def inspect(self, data):
        real = oracle.sha
        with patch.object(oracle, 'forecast', return_value=self.frozen), patch.object(oracle, 'sha',
                side_effect=lambda p: 'synthetic' if p in (oracle.FROZEN, oracle.CAPTURE) else real(p)), \
                patch.object(oracle, 'verify_build_binding'):
            return oracle.inspect(data, self.frozen)

    def rejected(self, mutation):
        data = deepcopy(self.data)
        count = len(self.frozen['cases'])
        for i in (0, count):
            mutation(data['cases'][i])
        with self.assertRaises((AssertionError, TypeError, KeyError)):
            self.inspect(data)

    def test_synthetic_identity_baseline(self):
        self.assertTrue(self.inspect(self.data)['all_identities_and_frames_exact'])

    def test_frozen_predictions_round_trip_through_json(self):
        self.assertEqual(self.frozen, json.loads(json.dumps(self.frozen)))

    def test_nonfinite_position_and_nonown_record(self):
        self.rejected(lambda r: r['frames'][0]['position'].__setitem__('x', float('nan')))
        self.rejected(lambda r: r['frames'][0]['records'].__setitem__('2', [dict(
            r['frames'][0]['records']['1'][0], x1=float('inf'))]))

    def test_nonfinite_query_and_poststop_position(self):
        self.rejected(lambda r: r['frames'][0]['crash']['query'].__setitem__(0, float('nan')))
        self.rejected(lambda r: r['frames'][0]['crash']['after_stop'].__setitem__('y', float('nan')))

    def test_record_container_and_missing_field(self):
        self.rejected(lambda r: r['frames'][0]['records'].__setitem__('0', None))
        self.rejected(lambda r: r['frames'][0]['records']['1'][0].pop('guid'))

    def test_missing_duplicate_frame_and_missing_target_return(self):
        self.rejected(lambda r: r['frames'].pop())
        self.rejected(lambda r: r['frames'][1].__setitem__('frame', 0))
        self.rejected(lambda r: r['returns'].__setitem__('targets', {}))

    def test_changed_frozen_binding(self):
        data = deepcopy(self.data)
        data['frozen_sha256'] = 'changed'
        with self.assertRaises(AssertionError):
            self.inspect(data)

    def test_wrong_identity_reports_failed_hypothesis(self):
        data = deepcopy(self.data)
        for index in (0, len(self.frozen['cases'])):
            frame = data['cases'][index]['frames'][0]
            frame['crash'] = dict(query=frame['crash']['query'], raw=[], targets=[])
        self.assertFalse(self.inspect(data)['all_identities_and_frames_exact'])

    def test_stop_observation_cannot_omit_returns(self):
        for name in ('stop_return', 'nearest', 'transport_return'):
            self.rejected(lambda r: r['frames'][0]['crash'].pop(name))

    def test_nearest_branches_require_complete_shapes(self):
        self.rejected(lambda r: r['frames'][0]['crash'].update(obstacle=True, nearest='corrupt'))
        self.rejected(lambda r: r['frames'][0]['crash'].update(obstacle=True, nearest={'x': 1.}))
        self.rejected(lambda r: r['frames'][0]['crash'].update(obstacle=True, nearest={'x': 1., 'z': 2.}))
        self.rejected(lambda r: r['frames'][0]['crash'].update(
            obstacle=True, nearest={'x': 1., 'z': 2.}, nearest_obstacle=True))
        data = deepcopy(self.data)
        for i in (0, len(self.frozen['cases'])):
            data['cases'][i]['frames'][0]['crash'].update(obstacle=True, nearest={'x': 1., 'z': 2.},
                nearest_obstacle=True, nearest_again=None, transport_return=False)
        self.assertTrue(self.inspect(data)['all_identities_and_frames_exact'])

    def test_selected_targets_must_follow_raw(self):
        self.rejected(lambda r: r['frames'][0]['crash'].__setitem__('raw', []))
        self.rejected(lambda r: r['frames'][0]['crash'].__setitem__('targets', []))
        self.rejected(lambda r: r['frames'][0]['crash']['raw'].append(987654321))
        self.rejected(lambda r: r['frames'][0]['crash']['raw'].append(900101))

    def test_setup_return_counts_and_values(self):
        self.rejected(lambda r: r['setup_returns'].pop('sub_tile'))
        self.rejected(lambda r: r['setup_returns']['buildings'].pop())
        self.rejected(lambda r: r['setup_returns']['buildings'][0].pop('value'))
        data = deepcopy(self.data)
        for i in (0, len(self.frozen['cases'])):
            data['cases'][i]['setup_returns']['buildings'][0]['value'] = False
        result = self.inspect(data)
        self.assertIs(result['cases'][0]['setup_returns']['buildings'][0]['value'], False)

    def test_imported_helpers_are_bound(self):
        for name in ('analysis/phase7k0-kit-contract/phase.py', 'tools/msw_normalize.py'):
            self.assertEqual(self.frozen['dependencies'][name], oracle.sha(oracle.ROOT / name))


if __name__ == '__main__':
    unittest.main()
