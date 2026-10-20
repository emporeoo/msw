"""Independent first-wave composition, stat and packet-template data checks."""
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

PHASE = Path(__file__).resolve().parents[1]
ROOT = PHASE.parents[1]
spec = importlib.util.spec_from_file_location('phase7j1_data_extractor_test', PHASE / 'extract_wave_data.py')
extractor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extractor)
DATA = json.loads((ROOT / 'server/combat_gateway/wave_data.json').read_text(encoding='utf-8'))


class WaveDataTests(unittest.TestCase):
    def test_regeneration_reproduces_production_bytes(self):
        self.assertEqual(extractor.OUT.read_bytes(), extractor.render(extractor.derive()))

    def test_full_wave_composition_and_due_times(self):
        expected = []
        for faction, starts, unit_ids in (
                (1, (2001, 2007, 2017), ((4124, 4125), (4041, 4042), (4124, 4125))),
                (2, (2023, 2029, 2039), ((4122, 4123), (4039, 4040), (4122, 4123)))):
            for lane, (start, ids) in enumerate(zip(starts, unit_ids), 1):
                for index, unit_id in enumerate((ids[0], ids[0], ids[1], ids[1])):
                    expected.append((start + index, faction, lane, unit_id,
                                     (13000 if lane == 2 else 8000) + index * 1000))
        actual = [(row['event_id'], row['faction'], row['way_point_id'], row['unit_id'], row['due_ms'])
                  for row in DATA['events']]
        self.assertEqual(sorted(expected), sorted(actual))
        self.assertEqual(24, len(actual))

    def test_source_spawn_positions_and_facings(self):
        positions = {(1, 1): [-415, 315, -347], (1, 2): [-344, 0, -344],
                     (1, 3): [-347, 45, -415], (2, 1): [347, 225, 415],
                     (2, 2): [344, 250, 344], (2, 3): [415, 150, 347]}
        for event in DATA['events']:
            self.assertEqual(positions[event['faction'], event['way_point_id']], event['pos'])
            self.assertEqual(1003, event['ai_id'])

    def test_level_zero_stats_and_models(self):
        melee = {4039, 4041, 4122, 4124}
        ranged = {4040, 4042, 4123, 4125}
        self.assertEqual(melee | ranged, {int(key) for key in DATA['units']})
        for key, unit in DATA['units'].items():
            close = int(key) in melee
            attrs = unit['attrs']
            self.assertEqual((0, 4, 42 if close else 41, 4 if close else 5),
                             (unit['level'], unit['unit_type'], unit['sub_type'], unit['model_id']))
            self.assertEqual((1226 if close else 765, 24 if close else 60,
                              1.25 if close else 0.667, 22, 0, 0),
                             (attrs['max_health'], attrs['atk_damage'], attrs['atk_speed'],
                              attrs['speed'], attrs['phy_armor'], attrs['mgc_resist']))
            self.assertEqual((55, 100, 3, 2.5),
                             (unit['attack_sight'], unit['sight'], unit['radius'], unit['model_radius']))

    def test_full_creation_templates_match_independent_values(self):
        for key, template in DATA['unit_templates'].items():
            close = int(key) in {4039, 4041, 4122, 4124}
            self.assertEqual({'2': 122600 if close else 76500, '7': 2, '10': 4,
                              '8': 42 if close else 41, '12': None, '17': 0, '18': 0,
                              '6': {'0': False, '1': 0}}, template['base'])
            self.assertEqual({'1': 24000 if close else 60000,
                              '6': 1226000 if close else 765000,
                              '8': 0, '9': 0, '14': 22000, '15': 0}, template['mods'])
            self.assertEqual([], template['summoner_spells'])
        historical = json.loads((ROOT / 'server/combat_gateway/damage_data.json').read_text(encoding='utf-8'))
        self.assertEqual(historical['unit_templates']['4039'], DATA['unit_templates']['4039'])

    def test_attack_spell_damage_and_missile(self):
        for spell_id, distance, powers in (('203900', 12, [1.4, 0.85, 0.5]),
                                            ('204000', 55, [1, 0.85, 0.5])):
            spell = DATA['spells'][spell_id]
            self.assertEqual(('soldier_atk', 1, distance, 'attack1'),
                             (spell['code'], spell['spell_type'], spell['distance'], spell['anim_name']))
            for damage, power in zip(spell['damage'], powers):
                self.assertEqual({'base': 1, 'type': 1, 'self_bonus': [{'power': power, 'source': 20}]}, damage)
        self.assertNotIn('missile', DATA['spells']['203900'])
        self.assertEqual([{'distance': 55, 'speed': 60, 'type': 3}], DATA['spells']['204000']['missile'])
        self.assertEqual(False, DATA['spells']['204303']['active'])

    def test_attack_animation_events(self):
        self.assertEqual(1000, DATA['anims']['4']['attack1']['len'])
        self.assertEqual(1000, DATA['anims']['5']['attack1']['len'])
        self.assertIn([2, 'hit', 414, ''], DATA['anims']['4']['attack1']['events'])
        self.assertIn([2, 'missile', 256, ''], DATA['anims']['5']['attack1']['events'])
        self.assertTrue(DATA['spells_active_equals_base'])
        self.assertTrue(DATA['anims_active_equals_base'])

    def test_rewards_and_all_share_rows(self):
        for key, reward in DATA['rewards'].items():
            self.assertEqual({'gold': 38, 'exp': 52} if int(key) in {4039, 4041, 4122, 4124}
                             else {'gold': 33, 'exp': 39}, reward)
        expected_exp = [(1, 1), (0.65, 0.65), (0.43, 0.43), (0.32, 0.32), (0.26, 0.26)]
        expected_gold = [(1, 0.65), (0.85, 0.35), (0.55, 0.275), (0.45, 0.22), (0.3, 0.2)]
        for reward_type, start, expected in [('exp', 11, expected_exp), ('gold', 16, expected_gold)]:
            for index, ratios in enumerate(expected):
                self.assertEqual(dict(hero_num=index + 1, kill_ratio=ratios[0], share_ratio=ratios[1],
                                      reward_type=reward_type, unit_type=4), DATA['shares'][str(start + index)])

    def test_source_priorities_and_bounded_scheduling(self):
        self.assertEqual((30, 30, 40, 60, 70), tuple(DATA['priorities'][str(key)] for key in (41, 42, 6, 1, 61)))
        self.assertEqual(1, DATA['max_waves'])
        self.assertTrue(all(event['init_spawn_time'] < event['spawn_diff'] for event in DATA['events']))
        self.assertTrue(all(event['due_ms'] <= 16000 for event in DATA['events']))
        self.assertEqual({'1', '2', '3'}, set(DATA['waypoints']))
        self.assertEqual(2000, DATA['constants']['SOLDIER_HATE_TIME'])

    def test_untrusted_or_unsupported_formula_is_refused(self):
        for formula in ('lambda level: __import__("os")', 'lambda level: level.real',
                        'lambda level: [0][0]', 'lambda level: pow(level, 2)'):
            with self.assertRaises(ValueError):
                extractor.at_level_zero({'lambda': formula})

    def test_hash_mismatch_refuses_before_dependency_import(self):
        with patch.object(extractor, 'sha', return_value='0' * 64):
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                extractor.research_reader()

    def test_supported_hero_sight_is_active_source_135(self):
        self.assertEqual({str(key): 135 for key in (1001, 1002, 1004, 1013, 1018)}, DATA['hero_sight'])
        pins = DATA['origin']['sources']
        self.assertEqual('52a82d46fa038f72c4bf3a5ff8b4df0c01a9264d9d62f5be73efaf16cfe8ad6e',
                         pins['production-hero-active']['sha256'])


if __name__ == '__main__':
    unittest.main()
