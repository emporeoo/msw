"""Wave-owned tower integration contracts; historical tower tests stay unchanged."""
import unittest

import msgpack

from server.combat_gateway.tests.test_phase7i1_tower import FIXTURE
from server.combat_gateway.tower_combat import Bullet, calc_soldier_power, DATA
from server.dev_gateway.protocol import decode


def args(frame):
    return msgpack.unpackb(decode(frame.payload, 'NotifyMessage')['message'], raw=False,
                           strict_map_key=False)


class WaveTowerTests(unittest.TestCase):
    def setUp(self):
        self.engine, self.runtime = FIXTURE.full_match()
        self.engine.enable_waves()
        self.towers = self.engine.towers
        self.spell = self.towers.spells[24]
        self.record = self.towers.buildings.units[24]
        self.hero = self.engine.heroes[11]
        for hero in self.engine.heroes.values():
            hero.x, hero.z = -1000, -1000
        self.hero.x, self.hero.z = self.record['x'] + 5, self.record['z']
        event = next(e for e in self.engine.waves.events if e['unit_id'] == 4124)
        self.soldier = self.engine.waves.create(event, 0)
        self.soldier.x, self.soldier.z = self.record['x'] + 10, self.record['z']
        self.engine.wave_sight.masks[self.soldier.guid] = {1, 2}

    def positions(self):
        return [dict(guid=h.guid, faction=h.faction, x=h.x, z=h.z,
                     is_dead=h.is_dead, unit_type=1) for h in self.engine.heroes.values()]

    def test_soldier_set_and_priority_over_unlocked_near_hero(self):
        self.towers._refresh_enemy_sets(self.positions())
        self.assertIn(self.soldier.guid, self.spell.soldier_enemy_set)
        self.assertEqual(self.soldier.guid, self.towers._find_attack_target(self.spell)['guid'])

    def test_current_hero_and_hate_hero_override_soldier(self):
        self.towers._refresh_enemy_sets(self.positions())
        self.spell.target_guid = self.hero.guid
        self.assertEqual(self.hero.guid, self.towers._find_attack_target(self.spell)['guid'])
        self.spell.target_guid = None
        self.spell.hate_heroes = [self.hero.guid]
        self.assertEqual(self.hero.guid, self.towers._find_attack_target(self.spell)['guid'])

    def test_soldier_nearest_tie_and_sticky_current(self):
        event = next(e for e in self.engine.waves.events if e['unit_id'] == 4125)
        ranged = self.engine.waves.create(event, 0)
        ranged.x, ranged.z = self.record['x'] + 6, self.record['z']
        self.engine.wave_sight.masks[ranged.guid] = {1, 2}
        self.towers._refresh_enemy_sets(self.positions())
        self.assertEqual(ranged.guid, self.towers._find_attack_target(self.spell)['guid'])
        self.spell.target_guid = self.soldier.guid
        self.assertEqual(self.soldier.guid, self.towers._find_attack_target(self.spell)['guid'])

    def test_hidden_soldier_cannot_be_selected(self):
        self.engine.wave_sight.masks[self.soldier.guid] = {1}
        self.towers._refresh_enemy_sets(self.positions())
        self.assertFalse(self.towers._can_select(self.spell, self.spell.soldier_enemy_set[self.soldier.guid]))

    def test_defense_toggle_sends_mod260_from_actual_pctr_result(self):
        before = self.towers.damage_reduce(24, 0)
        self.towers._refresh_enemy_sets(self.positions())
        self.assertTrue(self.spell.weak_defense_attr)
        self.assertAlmostEqual(.4, self.towers.damage_reduce(24, 0))
        self.assertAlmostEqual(.12, before)
        frames = [f for name, f in self.engine.events if name == 'NotifyUnitMod']
        self.assertIn([msgpack.ExtType(43, b'24'), {30: [1000, 400]}, 260], [args(f) for f in frames])
        self.soldier.is_dead = True
        self.towers._refresh_enemy_sets(self.positions())
        self.assertFalse(self.spell.weak_defense_attr)
        self.assertAlmostEqual(before, self.towers.damage_reduce(24, 0))

    def test_bd_buff_index_two_add_without_soldier_remove_on_entry(self):
        self.soldier.x += 500
        self.towers._refresh_enemy_sets(self.positions())
        self.assertTrue(self.spell.is_in_bd_state)
        key = self.spell.bd_state_guid
        adds = [args(f) for name, f in self.engine.events if name == 'NotifyAddBuff']
        self.assertIn([msgpack.ExtType(43, b'24'), msgpack.ExtType(43, b'24'),
                       2051003, key, 0, 0, 1, self.spell.spell_id, False, None, 661], adds)
        self.soldier.x = self.record['x'] + 10
        self.towers._refresh_enemy_sets(self.positions())
        self.assertFalse(self.spell.is_in_bd_state)
        removes = [args(f) for name, f in self.engine.events if name == 'NotifyDelBuff']
        self.assertIn([msgpack.ExtType(43, b'24'), 2051003, key,
                       msgpack.ExtType(43, b'24'), 662], removes)

    def test_nonhero_hit_uses_melee_index_zero_and_clears_stacks(self):
        self.spell.stack.add(0)
        self.spell.stack.add(0)
        self.towers._soldier_missile_hit(self.spell, self.soldier,
                                       Bullet(900, 24, self.soldier.guid, 0, 100), 100)
        result = self.spell.last_damage
        self.assertEqual(0, result['proto_index'])
        self.assertEqual(int(1226 * .24), result['damage'])
        self.assertEqual(0, result['addition'])
        self.assertEqual(1, result['ratio'])
        self.assertEqual(0, self.spell.stack.amount)
        self.assertEqual(1226 - int(1226 * .24), self.soldier.health)

    def test_ranged_index_one_and_no_hero_addition(self):
        event = next(e for e in self.engine.waves.events if e['unit_id'] == 4125)
        ranged = self.engine.waves.create(event, 0)
        self.towers._soldier_missile_hit(self.spell, ranged, Bullet(901, 24, ranged.guid, 0, 100), 100)
        self.assertEqual(1, self.spell.last_damage['proto_index'])
        self.assertEqual(int(765 * .3), self.spell.last_damage['damage'])
        self.assertEqual(765 - int(765 * .3), ranged.health)

    def test_tower_bullet_targets_wave_and_arrives_through_shared_hp(self):
        self.towers._refresh_enemy_sets(self.positions())
        self.towers._start_fire(self.spell, self.spell.soldier_enemy_set[self.soldier.guid], 0)
        bullet = self.towers.bullets[-1]
        self.assertEqual(self.soldier.guid, bullet.target_guid)
        self.towers._advance_bullets(bullet.due)
        self.assertLess(self.soldier.health, self.soldier.max_health)
        create = next(args(f) for name, f in self.engine.events if name == 'NotifyCreateBullet')
        self.assertEqual(self.soldier.guid, create[0][DATA['constants']['EBulletData']['TARGET_UNIT_GUID']])

    def test_tower_kill_wave_sends_248_attacker_ref_then_deletion(self):
        self.soldier.health = 1
        self.towers._soldier_missile_hit(self.spell, self.soldier,
                                       Bullet(902, 24, self.soldier.guid, 0, 100), 100)
        self.engine._flush_damage()
        self.engine._drain_deaths()
        self.assertTrue(self.soldier.is_dead)
        dies = [args(f) for name, f in self.engine.events if name == 'NotifyUnitDie']
        self.assertEqual(msgpack.ExtType(43, b'24'), dies[-1][0])
        self.assertIn(self.soldier.guid, self.engine.pending_delete)

    def test_soldier_destroys_tower_and_only_heroes_get_statistics(self):
        target = self.towers.target(24)
        target.health = 0
        self.assertTrue(self.towers.after_tower_hit(target, self.soldier.guid))
        self.assertTrue(target.is_dead)
        self.assertEqual(0, self.soldier.destroy_building_count)
        self.assertEqual(1, self.hero.assist_building_count)
        self.assertEqual(1, self.towers.faction_kill_building_info[1])

    def test_source_time_curves_are_restricted_and_exact_at_boundary(self):
        proto = self.towers.spell_row(24)['damage']
        for index, opening, later in ((0, .24, .21), (1, .3, .26)):
            power = proto[index]['target_bonus'][0]['power']
            self.assertEqual(opening, calc_soldier_power(power, 239999))
            self.assertEqual(later, calc_soldier_power(power, 240000))
        with self.assertRaises((ValueError, TypeError)):
            calc_soldier_power({'lambda': 'lambda level: dangerous()'}, 0)

    def test_wave_off_refresh_never_adds_wave_or_buff_state(self):
        engine, runtime = FIXTURE.full_match()
        for hero in engine.heroes.values():
            hero.x, hero.z = self.record['x'] + 5, self.record['z']
        rows = [dict(guid=h.guid, faction=h.faction, x=h.x, z=h.z,
                     is_dead=h.is_dead, unit_type=1) for h in engine.heroes.values()]
        before = len(engine.events)
        engine.towers._refresh_enemy_sets(rows)
        self.assertEqual(before, len(engine.events))
        self.assertEqual({}, engine.wave_units)


if __name__ == '__main__':
    unittest.main()
