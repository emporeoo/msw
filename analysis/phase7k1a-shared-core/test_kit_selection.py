"""The production OD-A1 selection port reproduces every captured native Aggregate output."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NATIVE = ROOT / 'analysis/phase7k0b-native-contracts'
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(NATIVE))
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.kit_selection import BOTH, FRIENDLY, HOSTILE, SelectionIndex
import domain_sweep_v9 as v9
import rehash_sweep_v11 as v11
import selection_predictions_v8 as v8

BUILDINGS = json.loads((ROOT / 'analysis/phase7c9-collision-replication/mapper_buildings.json').read_text())


def index(center, units, reverse=False):
    world = SelectionIndex()
    for row in (list(reversed(BUILDINGS)) if reverse else BUILDINGS):
        m = row['mapper']
        world.add_building(m['id'], m['faction'], m['x'], m['z'], m['model_radius'])
    world.add_unit(900001, 1, center[0], center[1], 5.5)
    for gid, faction, x, z in units:
        world.add_unit(gid, faction, x, z, 5.5)
    return world


def ids(result):
    return [guid for _, guid in result]


def replay(spec, row, modes):
    world = index(spec['center'], spec['units'])
    out = []
    for i, frame in enumerate(spec['frames']):
        for action in frame['actions']:
            if action[0] == 'transport':
                world.transport(action[1], action[2], action[3])
            elif action[0] == 'remove':
                world.remove_unit(action[1])
            elif action[0] == 'add':
                world.add_unit(action[1], action[2], action[3], action[4], 5.5)
        if spec['moving']:
            world.update({int(g): tuple(p) for g, p in row['frames'][i]['positions'].items()})
        else:
            world.update({})
        out.append([ids(world.aggregate(q[0], *q[1:], 1, mode)) for q in frame['queries'] for mode in modes])
    return out


class KitSelectionTests(unittest.TestCase):
    def test_v9_hostile_sweep(self):
        data = json.loads(v9.CAPTURES['selection'].read_text())
        specs = v9.selection_specs(v9.terrain().grid)
        for spec, row in zip(specs, data['cases'][:len(specs)]):
            native = [[q['members'] for q in f['queries']] for f in row['frames']]
            self.assertEqual(replay(spec, row, [HOSTILE]), native, spec['id'])

    def test_v10_friendly_and_both_sweep(self):
        data = json.loads((NATIVE / 'private/session11/phase7k0-b-selection-v10.json').read_text())
        specs = v9.selection_specs(v9.terrain().grid)
        for spec, row in zip(specs, data['cases'][:len(specs)]):
            native = [[q['members'] for q in f['queries']] for f in row['frames']]
            self.assertEqual(replay(spec, row, [FRIENDLY, BOTH]), native, spec['id'])

    def test_v11_multi_mover_rehash(self):
        data = json.loads(v11.CAPTURE.read_text())
        for spec, row in zip(v11.specs(), data['cases'][:v11.CASES]):
            native = [[q['members'] for q in f['queries']] for f in row['frames']]
            self.assertEqual(replay(spec, row, [HOSTILE]), native, spec['id'])

    def test_v8_mixed_cap_and_transport(self):
        data = json.loads(v8.CAPTURE.read_text())
        cases = {row['input']['id']: row for row in data['cases'][:5]}
        for spec in v8.specs():
            row = cases[spec['id']]
            units = [[gid, 2, x, z] for gid, x, z in spec['units']]
            world = index(spec['center'], units, spec.get('reverse', False))
            if spec['kind'] == 'transport':
                for gid, x, z in spec['moves']:
                    world.transport(gid, x, z)
                self.assertEqual(ids(world.aggregate('circle', *spec['center'], spec['radius'], 0., 0., 1, HOSTILE)),
                                 row['queries'][0]['sorted'])
            elif spec['kind'] == 'static':
                self.assertEqual(ids(world.aggregate('circle', *spec['center'], spec['radius'], 0., 0., 1, HOSTILE)),
                                 row['queries'][0]['sorted'], spec['id'])

    def test_domain_preconditions_fail_closed(self):
        world = SelectionIndex()
        with self.assertRaises(UnsupportedCombat):
            world.add_unit(1, 1, 0., 0., 2.5)
        with self.assertRaises(UnsupportedCombat):
            world.add_building(2, 1, 0., 0., 5., shape='obb')
        world.add_unit(3, 1, 0., 0., 5.5)
        with self.assertRaises(UnsupportedCombat):
            world.aggregate('ring', 0., 0., 10., 5., 0., 1, HOSTILE)
        with self.assertRaises(UnsupportedCombat):
            for guid in range(10, 600):
                world.add_unit(guid, 2, (guid % 40) * 50., (guid // 40) * 50., 5.5)


if __name__ == '__main__':
    unittest.main()
