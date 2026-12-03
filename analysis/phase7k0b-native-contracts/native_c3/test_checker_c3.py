"""Regression mutations for independently found native-checker gaps."""
import copy
import json
import unittest
from unittest.mock import patch

import force_nonflat_c3 as candidate


class CheckerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = json.loads(candidate.FROZEN.read_text())
        assert cls.frozen == candidate.forecast()
        rows = []
        for repetition in (0, 1):
            for want in cls.frozen['cases']:
                frames = [dict(frame=f['frame'], position=dict(x=f['x'], y=f['y'], z=f['z'], r=0., o=0.),
                               records={'0': [], '1': copy.deepcopy(f['records']), '2': []}, terrain_height=f['terrain'])
                          for f in want['frames']]
                x, y, z = want['start']
                rows.append(dict(input=want['input'], repetition=repetition, returns=dict(add_source=True, translate=True),
                                 start_obstacle=False, resolved_destination=want['resolved'], branch=want['branch'],
                                 initial_position=dict(x=x, y=y, z=z, r=0., o=0.), frames=frames))
        cls.data = dict(version=14, native_sha256=candidate.v9.NATIVE, run_env=0, fps=30,
                        repetitions=2, errors=[], cases=rows)

    def check(self, data):
        real_sha = candidate.sha
        with patch.object(candidate, 'forecast', return_value=self.frozen), patch.object(
                candidate, 'sha', side_effect=lambda p: 'synthetic' if p == candidate.CAPTURE else real_sha(p)):
            return candidate.compare(data, self.frozen)

    def mutate(self, callback):
        data = copy.deepcopy(self.data)
        for index in (0, 24):
            callback(data['cases'][index]['frames'])
        with self.assertRaises((AssertionError, TypeError, KeyError)):
            self.check(data)

    def test_finite_baseline(self):
        self.assertTrue(self.check(self.data)['passed'])

    def test_nonfinite_position(self):
        for value in (float('nan'), float('inf'), -float('inf')):
            self.mutate(lambda frames: frames[0]['position'].__setitem__('x', value))

    def test_nonfinite_trans(self):
        self.mutate(lambda frames: frames[0]['records']['1'][0].__setitem__('x1', float('nan')))

    def test_record_shape(self):
        self.mutate(lambda frames: frames[0]['records'].__setitem__('0', ['junk']))
        self.mutate(lambda frames: frames[0]['records'].__setitem__('2', {}))

    def test_missing_last_frame(self):
        self.mutate(lambda frames: frames.pop())

    def test_other_trans_fields_are_exact(self):
        self.mutate(lambda frames: frames[0]['records']['1'][0].__setitem__('guid', 1))


if __name__ == '__main__':
    unittest.main(verbosity=2)
