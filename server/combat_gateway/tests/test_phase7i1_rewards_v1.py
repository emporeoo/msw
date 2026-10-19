"""Source-derived closure contracts; the reviewed tower tests remain untouched."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

import msgpack

from server.combat_gateway.tests.test_phase7i1_tower import (
    FIXTURE, HUMAN, ENEMY_TOWER, drive, frame, human_at_tower, send_attack, until)

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7i1-tower-combat'


def args(event):
    from server.dev_gateway.protocol import decode
    return msgpack.unpackb(decode(event.payload, 'NotifyMessage')['message'],
                           raw=False, strict_map_key=False)


class RewardTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.runtime = FIXTURE.full_match()
        self.buildings = self.engine.towers.buildings
        self.target = self.engine.tower_target(ENEMY_TOWER)
        for hero in self.engine.heroes.values():
            hero.x, hero.z = self.target.x + 500, self.target.z
        self.attacker = self.engine.heroes[HUMAN]
        self.attacker.x, self.attacker.z = self.target.x + 30, self.target.z
        self.before = {g: (h.gold, h.total_gold, h.exp, h.total_exp)
                       for g, h in self.engine.heroes.items()}

    def settle(self):
        self.target.health = 0  # Integration fixture only, never installed on a device.
        self.assertTrue(self.engine.towers.after_tower_hit(self.target, HUMAN))

    def banner(self):
        return [f for _, n, f in self.buildings.events if n == 'NotifyUIKillTowerEvent']

    def gains(self):
        return {g: h.gold - self.before[g][0] for g, h in self.engine.heroes.items()}

    def test_one_near_hero_and_all_faction_recipients(self):
        self.settle()
        self.assertEqual(self.gains(), {g: (280 if g == 11 else 30 if g < 16 else 0)
                                      for g in range(11, 21)})
        for guid, hero in self.engine.heroes.items():
            self.assertEqual(hero.total_gold - self.before[guid][1], self.gains()[guid])
            self.assertEqual((hero.exp, hero.total_exp), self.before[guid][2:])

    def test_separate_pool_rounding_with_three_nearby(self):
        for guid in (12, 13):
            self.engine.heroes[guid].x = self.target.x + 25
        self.settle()
        self.assertEqual([self.gains()[g] for g in range(11, 16)], [113, 113, 113, 30, 30])
        self.assertEqual(sum(self.gains().values()), 399)

    def test_distance_boundary_uses_centres_without_model_radii(self):
        self.engine.heroes[12].x = self.target.x + 80
        self.engine.heroes[13].x = self.target.x + 80.001
        self.engine.heroes[13].model_radius = 50
        self.settle()
        self.assertEqual([self.gains()[g] for g in (11, 12, 13)], [155, 155, 30])

    def test_dead_and_offline_teammates_are_paid(self):
        hero = self.engine.heroes[12]
        hero.is_dead, hero.health = True, 0
        hero.x = self.target.x + 40
        self.settle()
        self.assertEqual(self.gains()[12], 155)
        self.assertEqual(self.gains()[15], 30)
        self.assertEqual(hero.assist_building_count, 0)

    def test_killer_outside_radius_has_no_nearby_bonus(self):
        self.attacker.x = self.target.x + 100
        self.settle()
        self.assertEqual([self.gains()[g] for g in range(11, 16)], [30] * 5)

    def test_team_size_is_not_hardcoded(self):
        for guid in (14, 15):
            del self.engine.heroes[guid]
        self.settle()
        self.assertEqual([self.gains()[g] for g in (11, 12, 13)], [300, 50, 50])

    def test_banner_exact_payload_and_all_audience(self):
        self.settle()
        attacker, victim, data, opcode = args(self.banner()[0])
        # Closure review repair: units travel as ExtType 43 (was raw ints, which the
        # client's kill panel cannot read).
        self.assertEqual((attacker, victim, opcode), (msgpack.ExtType(43, b'11'),
                         msgpack.ExtType(43, str(ENEMY_TOWER).encode()), 462))
        self.assertEqual((data[1], data[2]), (1, 0))
        self.assertEqual(set(data), {1, 2, 'gold_obtain_info'})
        self.assertEqual(set(data['gold_obtain_info']), {str(g).encode() for g in range(11, 16)})
        for guid in range(11, 16):
            hero = self.engine.heroes[guid]
            self.assertEqual(data['gold_obtain_info'][str(guid).encode()],
                             [[hero.gold, hero.total_gold], self.gains()[guid]])
        self.assertIsNone(next(a for a, n, _ in self.buildings.events
                               if n == 'NotifyUIKillTowerEvent'))

    def test_248_has_same_reward_infos_and_cure_has_none(self):
        drive(self.runtime, 15000)
        self.settle()
        dies = [args(f) for _, n, f in self.buildings.events if n == 'NotifyUnitDie']
        self.assertIsNone(dies[0][3])
        self.assertIsNone(dies[0][4])
        self.assertEqual(dies[1][3], args(self.banner()[0])[2]['gold_obtain_info'])
        self.assertEqual(dies[1][4], {str(g).encode(): self.engine.heroes[g].exp
                                    for g in range(11, 16)})

    def test_duplicate_terminal_and_lifecycle_calls_do_not_settle_twice(self):
        self.settle()
        gains = self.gains()
        for _ in range(3):
            self.assertFalse(self.engine.towers.after_tower_hit(self.target, HUMAN))
            self.assertFalse(self.buildings.kill_tower(ENEMY_TOWER, HUMAN))
        self.assertEqual(self.gains(), gains)
        self.assertEqual(len(self.banner()), 1)
        self.assertEqual(self.attacker.destroy_building_count, 1)

    def test_nonterminal_hit_has_no_reward_or_banner(self):
        self.assertFalse(self.engine.towers.after_tower_hit(self.target, HUMAN))
        self.assertFalse(self.banner())
        self.assertEqual(sum(self.gains().values()), 0)

    def test_game_over_is_inert(self):
        self.engine.game_over = True
        self.target.health = 0
        self.assertFalse(self.engine.towers.after_tower_hit(self.target, HUMAN))
        self.assertFalse(self.banner())
        self.assertEqual(sum(self.gains().values()), 0)

    def test_disabled_settlement_preserves_notice_and_none_infos(self):
        self.engine.settlement_salary = False
        self.settle()
        self.assertEqual(sum(self.gains().values()), 0)
        self.assertIsNone(args(self.banner()[0])[2]['gold_obtain_info'])
        self.assertEqual(self.attacker.destroy_building_count, 1)

    def test_faction_two_and_independent_tower_counts(self):
        self.settle()
        target = self.engine.tower_target(23)
        target.health = 0
        hero = self.engine.heroes[16]
        hero.x, hero.z = target.x + 30, target.z
        self.assertTrue(self.engine.towers.after_tower_hit(target, 16))
        first, second = [args(f)[2] for f in self.banner()]
        self.assertEqual((first[1], first[2]), (1, 0))
        self.assertEqual((second[1], second[2]), (1, 1))
        self.assertEqual(self.gains()[16], 280)
        self.assertEqual(self.engine.faction_kill_info, {1: 0, 2: 0})
        self.assertTrue(self.engine.is_first_blood)

    def test_recent_damaging_and_nearby_building_assists(self):
        self.engine.tick = 10001
        self.target.be_attacked = {12: 1, 13: 0, HUMAN: 10001}
        self.engine.heroes[14].x = self.target.x + 40
        self.engine.heroes[12].is_dead = True
        self.settle()
        self.assertEqual([self.engine.heroes[g].assist_building_count for g in (11, 12, 13, 14)],
                         [0, 1, 0, 1])
        self.assertEqual(self.attacker.kill_count, 0)
        self.assertEqual(self.attacker.kill_any_unit_cnt, 1)

    def test_production_attack_lifecycle_journal_and_retained_sync(self):
        drive(self.runtime, 15000)
        hero, movement = human_at_tower(self.engine, self.runtime)
        frame(self.engine, self.runtime)
        self.target.health = 10
        start = len(self.runtime.journal)
        gold_before = hero.gold
        self.assertTrue(send_attack(self.engine, movement, ENEMY_TOWER)['queued'])
        until(self.runtime, lambda: self.target.health < 10, 18000)
        self.assertGreater(self.target.health, 0)
        self.assertFalse(self.banner())
        until(self.runtime, lambda: self.target.is_dead, 20000)
        frame(self.engine, self.runtime)
        frame(self.engine, self.runtime)
        rows = self.runtime.journal[start:]
        names = [n for _, _, n, _ in rows]
        sequence = [n for n in names if n in ('NotifyDamage', 'NotifyUIKillTowerEvent',
                    'NotifyUnitDie', 'NotifyShowTowerCureCd', 'NotifyDelUnit')]
        self.assertEqual(sequence, ['NotifyDamage', 'NotifyUIKillTowerEvent', 'NotifyUnitDie',
                         'NotifyShowTowerCureCd', 'NotifyUnitDie', 'NotifyDelUnit', 'NotifyDelUnit'])
        self.assertNotIn('NotifyUIKillHeroEvent', names)
        self.assertNotIn('NotifyUnitExp', names)
        self.assertGreaterEqual(hero.gold - gold_before, 280)
        for faction in (1, 2):
            _, delivered = self.runtime.drain(0, faction=faction)
            self.assertEqual(sum(n == 'NotifyUIKillTowerEvent' for n, _ in delivered), 1)
        self.assertEqual(self.engine.gold_rows()[0][1], int(hero.gold * 100))
        self.assertEqual(sum(r.get('event') == 'tower_rewards'
                             for r in self.engine.towers.results), 1)

    def test_close_discards_match_counters(self):
        self.settle()
        self.engine.towers.close()
        self.assertEqual(self.engine.towers.faction_kill_building_info, {1: 0, 2: 0})


class SourceDataTests(unittest.TestCase):
    def test_all_rows_from_restricted_extractor_and_pinned_sources(self):
        spec = importlib.util.spec_from_file_location('reward_extract', PHASE / 'extract_tower_rewards.py')
        module = importlib.util.module_from_spec(spec)
        import sys
        sys.path.insert(0, str(PHASE))
        try:
            spec.loader.exec_module(module)
            data = json.loads((ROOT / 'server/combat_gateway/tower_reward_data.json').read_text())
            self.assertEqual(module.extract(), data)
        finally:
            sys.path.remove(str(PHASE))
        self.assertEqual(len(data['towers']), 18)
        self.assertEqual(data['towers']['4063'], dict(assist_gold=250, share_gold=150, exp=0))
        self.assertEqual(data['towers']['4064'], dict(assist_gold=300, share_gold=150, exp=0))
        self.assertEqual(data['towers']['4065'], dict(assist_gold=350, share_gold=150, exp=0))
        for name, digest in data['sources'].items():
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest)


if __name__ == '__main__':
    unittest.main()
