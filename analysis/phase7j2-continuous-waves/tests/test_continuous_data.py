"""Continuous-wave data checked against independent, accepted research records."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

PHASE = Path(__file__).resolve().parents[1]
ROOT = PHASE.parents[1]
spec = importlib.util.spec_from_file_location('j2_data_test_extractor', PHASE / 'extract_wave_schedule_data.py')
extractor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extractor)
DATA = json.loads(extractor.OUT.read_text(encoding='utf-8'))
ORACLE = json.loads((PHASE / 'wave2_research_tables.json').read_text(encoding='utf-8'))
RESEARCH = json.loads((ROOT / 'analysis/phase7j1-first-wave/wave_research_data.json').read_text(encoding='utf-8'))


class ContinuousWaveDataTests(unittest.TestCase):
    def test_regeneration_is_deterministic_and_preserves_first_wave_bytes(self):
        expected = extractor.OUT.read_bytes()
        self.assertEqual(expected, extractor.render(extractor.derive()))
        self.assertEqual(expected, extractor.render(extractor.derive()))
        self.assertEqual('b5227556f4524dfefc284e2bdf4894b2633bf71055f4ef43dcba203c34f1351e',
                         hashlib.sha256((ROOT / 'server/combat_gateway/wave_data.json').read_bytes()).hexdigest())

    def test_hash_failure_refuses_before_import(self):
        with patch.object(extractor, 'HELPER_SHA256', '0' * 64):
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                extractor.derive()

    def test_untrusted_formulas_refuse_and_python2_division_is_preserved(self):
        for formula in ('lambda level: __import__("os")', 'lambda level: level.real',
                        'lambda level: [0][0]', 'lambda level: pow(level, 2)'):
            with self.assertRaises(ValueError):
                extractor.at_level({'lambda': formula}, 10)
        self.assertEqual(1, extractor.at_level({'lambda': 'lambda level: level / 2'}, 3))
        self.assertEqual(1.5, extractor.at_level({'lambda': 'lambda level: level / 2.0'}, 3))

    def test_all44_events_equal_independent_source_extract(self):
        self.assertEqual(list(range(2001, 2045)), [row['event_id'] for row in DATA['events']])
        self.assertIsNone(DATA['max_waves'])
        for row in DATA['events']:
            source = dict(RESEARCH['events'][str(row['event_id'])])
            source.pop('_module')
            source.update(event_id=row['event_id'], due_ms=source['init_spawn_time'] * 1000 + 8000)
            self.assertEqual(source, row)
            self.assertNotIn('replace', row)

    def test_all816_level_stats_speeds_and_rewards_equal_independent_oracle(self):
        self.assertEqual(set(ORACLE['stats']), set(DATA['units']))
        self.assertEqual(16, len(DATA['units']))
        for unit_id, unit in DATA['units'].items():
            self.assertEqual(51, len(unit['levels']))
            for level, row in enumerate(unit['levels']):
                with self.subTest(unit=unit_id, level=level):
                    expected = ORACLE['stats'][unit_id]['levels'][level]
                    self.assertEqual(level, row['level'])
                    for attr, value in expected.items():
                        if attr not in ('level', 'speed'):
                            self.assertEqual(value, row['attrs'][attr], attr)
                    self.assertEqual(expected['speed'], row['scaled_speed'])
                    reward = {name: value for name, value in ORACLE['rewards'][unit_id][level].items()
                              if name != 'level'}
                    self.assertEqual(reward, row['reward'])
                    expected_mods = {
                        '1': int(expected['atk_damage'] * 1000),
                        '6': int(expected['max_health'] * 1000),
                        '8': int(expected['phy_armor'] * 1000),
                        '9': int(expected['mgc_resist'] * 1000),
                        '14': 22000, '15': 0}
                    self.assertEqual(expected_mods, row['template']['mods'])
                    self.assertEqual(int(expected['max_health'] * 100), row['template']['base']['2'])
                    self.assertEqual(unit['sub_type'], row['template']['base']['8'])
                    self.assertEqual(22, row['attrs']['speed'])

    def test_all16_spell_animation_and_priority_rows(self):
        self.assertEqual(ORACLE['spells'], DATA['spell_formulas'])
        self.assertEqual(ORACLE['anims'], DATA['anims'])
        tower = json.loads((ROOT / 'server/combat_gateway/tower_data.json').read_text(encoding='utf-8'))
        for subtype, soldier_priority, tower_priority, damage_index in ((43, 10, 10, 3), (44, 30, 9, 2)):
            self.assertEqual(soldier_priority, DATA['priorities'][str(subtype)])
            self.assertEqual(tower_priority, tower['constants']['SELECT_SOLDIER_PRIORITY'][str(subtype)])
            self.assertEqual(damage_index, tower['constants']['DAMAGE_PROTO_INDEX'][str(subtype)])
        for spell, distance, powers in (('203810', 40, [1, 3, .7]), ('204311', 15, [1, .25, .5])):
            self.assertEqual(distance, DATA['spells'][spell]['distance'])
            self.assertEqual(powers, [row['self_bonus'][0]['power'] for row in DATA['spells'][spell]['damage']])
        self.assertEqual([{'distance': 40, 'speed': 60, 'type': 3}], DATA['spells']['203810']['missile'])
        self.assertNotIn('missile', DATA['spells']['204311'])
        self.assertIn([2, 'missile', 210, ''], DATA['anims']['6']['attack1']['events'])
        self.assertIn([2, 'hit', 266, ''], DATA['anims']['7']['attack1']['events'])

    def test_source_attack_speed_one_cooldown_and_animation_rate(self):
        from server.combat_gateway.soldier_combat import timing
        self.assertEqual((1000, 1000 / 1100, 1000.0), timing(1.0))
        for unit in DATA['units'].values():
            if unit['sub_type'] in (43, 44):
                self.assertEqual(1.0, unit['attrs']['atk_speed'])
                self.assertEqual(1000, DATA['anims'][str(unit['model_id'])]['attack1']['len'])

    def test_building_way_table_excludes_pedestals_and_retains_lane_towers(self):
        towers = {4051, 4052, 4053, 4059, 4060, 4061, 4063, 4064, 4065,
                  4066, 4067, 4068, 4069, 4070, 4071, 4072, 4073, 4074}
        self.assertTrue(all(str(unit_id) in DATA['way_buildings'] for unit_id in towers))
        self.assertTrue(all(str(unit_id) not in DATA['way_buildings'] for unit_id in range(4301, 4321)))
        self.assertTrue(all(row['sub_type'] in (631, 632, 633) for row in DATA['way_buildings'].values()))


if __name__ == '__main__':
    unittest.main()
