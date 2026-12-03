"""Synthetic checker tests for ``trigger_oracle_k1b.compare`` (tooling review R7).

A capture is synthesized from the forecast as an exact native run would look, then mutated
one defect at a time. No device data is read.
"""
import copy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trigger_oracle_k1b as oracle
from server.combat_gateway.kit_triggers import f32

SHA = 'f' * 64


def synthetic(frozen):
    rows = []
    for want in frozen['cases']:
        case = want['case']
        setup = [['Create', None, True], ['SetFPS', None, None], ['SetObstacleTable', None, None],
                 ['SetUseWorldCoor', None, None], ['SetRunEnv', None, None]]
        if case['map']:
            setup += [['AddBuilding', b['mapper']['id'], True] for b in oracle.map_buildings()]
        setup += [['AddBuilding', b['id'], True] for b in case['buildings']]
        for u in case['units']:
            setup += [['AddUnit', u['id'], True], ['SetNoObstacle', u['id'], None]]
        positions = {u['id']: [f32(u['x']), f32(u['z'])] for u in case['units']}
        steps = []
        for change, predicted in zip(case['steps'], want['predicted']):
            calls = [['SimpleTransport', g, None] for g, _, _ in change['moves']]
            for g, x, z in change['moves']:
                positions[g] = [f32(x), f32(z)]
            for g in change['remove_units']:
                calls += [['RemoveUnit', g, None], ['RemovedEcho', g, 'None']]
            for g in change['remove_units']:
                positions.pop(g)
            for u in change['add_units']:
                calls += [['AddUnit', u['id'], True], ['SetNoObstacle', u['id'], None]]
                positions[u['id']] = [f32(u['x']), f32(u['z'])]
            calls += [['RemoveGadgets', t, r] for t, r in zip(change['remove_triggers'], predicted['remove_gadgets'])]
            calls += [['AddGadgets', t['id'], r] for t, r in zip(change['add_triggers'], predicted['add_gadgets'])]
            steps.append(dict(calls=calls, update=dict(triggers=copy.deepcopy(predicted['rows'])),
                              positions={str(g): list(p) for g, p in positions.items()}))
        teardown = [['RemoveUnit', g, None] for g in positions] + [['Terminate', None, None]]
        rows.append(dict(name=case['name'], inputs=case, setup=setup, steps=steps, teardown=teardown))
    cases = [dict(row, repetition=r) for r in (0, 1) for row in copy.deepcopy(rows)]
    return dict(version=2, native_sha256=oracle.NATIVE, frozen_sha256=SHA, repetitions=2, run_env=0,
                gadget_trigger_unit=5, faction_constants=dict(friendly=256, hostile=512, both=768),
                cases=cases, errors=[])


class Checker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = oracle.forecast()
        cls.base = synthetic(cls.frozen)
        cls.count = len(cls.frozen['cases'])

    def run_compare(self, data):
        return oracle.compare(data, self.frozen, SHA)

    def both(self, data, index, mutate):
        for offset in (0, self.count):
            mutate(data['cases'][index + offset])
        return data

    def index(self, name):
        return next(i for i, w in enumerate(self.frozen['cases']) if w['case']['name'] == name)

    def test_exact_synthetic_capture_passes(self):
        result = self.run_compare(copy.deepcopy(self.base))
        self.assertTrue(result['exact'])
        self.assertEqual(result['statuses'], {'exact': self.count})
        self.assertEqual(result['updates'], 110)

    def test_falsy_or_malformed_update_raises(self):
        for bad in (None, {}, False, {'triggers': None}, {'triggers': [], 'extra': 1},
                    {'triggers': [{'id': '7', 'enter': [], 'leave': []}]},
                    {'triggers': [{'id': 7, 'enter': (1,), 'leave': []}]}):
            with self.subTest(bad=bad):
                data = self.both(copy.deepcopy(self.base), 0, lambda c: c['steps'][0].__setitem__('update', bad))
                with self.assertRaises(AssertionError):
                    self.run_compare(data)

    def test_rejected_add_unit_is_inconclusive_setup_not_exact(self):
        i = self.index('building-grid')
        data = self.both(copy.deepcopy(self.base), i, lambda c: c['setup'][-2].__setitem__(2, False))
        row = next(r for r in self.run_compare(data)['cases'] if r['name'] == 'building-grid')
        self.assertEqual(row['status'], 'inconclusive setup')

    def test_rejected_add_building_is_inconclusive_even_when_membership_agrees(self):
        i = self.index('building-grid')

        def mutate(case):
            next(c for c in case['setup'] if c[0] == 'AddBuilding' and c[1] == 800002)[2] = False
        data = self.both(copy.deepcopy(self.base), i, mutate)
        result = self.run_compare(data)
        self.assertFalse(result['exact'])
        self.assertEqual(next(r for r in result['cases'] if r['name'] == 'building-grid')['status'],
                         'inconclusive setup')

    def test_none_is_not_success_for_confirmed_calls(self):
        data = self.both(copy.deepcopy(self.base), 0, lambda c: c['setup'][5].__setitem__(2, None))
        self.assertEqual(self.run_compare(data)['cases'][0]['status'], 'inconclusive setup')

    def test_placement_mismatch_is_inconclusive_placement(self):
        data = self.both(copy.deepcopy(self.base), 0,
                         lambda c: c['steps'][1]['positions']['900010'].__setitem__(0, 123.0))
        self.assertEqual(self.run_compare(data)['cases'][0]['status'], 'inconclusive placement')

    def test_membership_difference_is_a_residual(self):
        data = self.both(copy.deepcopy(self.base), 0,
                         lambda c: c['steps'][0]['update']['triggers'][0]['enter'].append(900010))
        row = self.run_compare(data)['cases'][0]
        self.assertEqual(row['status'], 'membership residual')
        self.assertEqual(row['membership_mismatches'][0]['step'], 0)

    def test_gadget_return_difference_is_a_residual(self):
        i = self.index('duplicate-trigger-id')
        data = self.both(copy.deepcopy(self.base), i, lambda c: c['steps'][1]['calls'][0].__setitem__(2, True))
        row = next(r for r in self.run_compare(data)['cases'] if r['name'] == 'duplicate-trigger-id')
        self.assertEqual(row['status'], 'gadget return residual')

    def test_integer_gadget_return_is_not_a_boolean_match(self):
        i = self.index('duplicate-trigger-id')
        data = self.both(copy.deepcopy(self.base), i, lambda c: c['steps'][1]['calls'][0].__setitem__(2, 0))
        row = next(r for r in self.run_compare(data)['cases'] if r['name'] == 'duplicate-trigger-id')
        self.assertEqual(row['status'], 'gadget return residual')

    def test_removed_unit_still_present_is_inconclusive_setup(self):
        i = self.index('removal')

        def mutate(case):
            echo = next(c for c in case['steps'][1]['calls'] if c[0] == 'RemovedEcho')
            echo[2] = "{'x': 2.0, 'z': 0.0}"
        data = self.both(copy.deepcopy(self.base), i, mutate)
        row = next(r for r in self.run_compare(data)['cases'] if r['name'] == 'removal')
        self.assertEqual(row['status'], 'inconclusive setup')

    def test_other_returns_are_aggregated_at_top_level(self):
        result = self.run_compare(copy.deepcopy(self.base))
        self.assertEqual(result['observed_other_returns']['SimpleTransport'], ['None'])
        self.assertIn('Terminate', result['observed_other_returns'])

    def test_nonidentical_repetition_raises(self):
        data = copy.deepcopy(self.base)
        data['cases'][self.count]['steps'][0]['update']['triggers'] = []
        with self.assertRaises(AssertionError):
            self.run_compare(data)

    def test_structural_drift_raises(self):
        mutations = (
            lambda c: c['steps'][1]['calls'].pop(),
            lambda c: c['steps'][1]['positions'].pop('900001'),
            lambda c: c['teardown'].pop(),
            lambda c: c['setup'].pop(1),
            lambda c: c['inputs'].__setitem__('name', 'other'),
        )
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                with self.assertRaises(AssertionError):
                    self.run_compare(self.both(copy.deepcopy(self.base), 0, mutate))

    def test_header_gates_raise(self):
        for key, value in (('errors', [{}]), ('run_env', 1), ('gadget_trigger_unit', 4), ('frozen_sha256', 'x'),
                           ('faction_constants', dict(friendly=512, hostile=256, both=768)),
                           ('faction_constants', dict(friendly=256, hostile=512, both=None))):
            with self.subTest(key=key):
                data = copy.deepcopy(self.base)
                data[key] = value
                with self.assertRaises(AssertionError):
                    self.run_compare(data)


if __name__ == '__main__':
    unittest.main()
