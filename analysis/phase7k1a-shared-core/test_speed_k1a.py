"""7K-1A speed path: source speed consumer, SpeedSpecialModify and kit-owned fountain damping."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core, kit_speed
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.fountain import Fountain
import speed_source_k1a as evidence


class SpeedSource(unittest.TestCase):
    def test_source_record_reproduces_and_binds_exact_native_comparison(self):
        value = evidence.derive()
        self.assertEqual(value, json.loads(evidence.TARGET.read_text()))
        self.assertEqual(value['runtime'], json.loads(evidence.PRODUCTION.read_text()))

    def test_python2_round_and_floor(self):
        self.assertEqual(kit_speed.py2_round(36.125, 2), 36.13)  # exact half, away from zero
        self.assertEqual(kit_speed.py2_round(2.675, 2), 2.67)    # binary value is below the half
        self.assertEqual(kit_speed.mover_speed(56.599999999999994), 56.6)
        self.assertEqual(kit_speed.mover_speed(0.0), 1e-05)
        with self.assertRaises(UnsupportedCombat):
            kit_speed.mover_speed(float('nan'))


class SpeedPath(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.addCleanup(self.combat.close)
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.movement = SimpleNamespace(unit_guid=11, actor_guid=self.hero.actor_guid, speed=36.0,
                                        mapper=SimpleNamespace(speed=36.0), x=-495, z=-519)
        self.combat.runtime.register_lane(self.movement, self.hero.faction)
        self.spell = kit_core.Spell(100151, 'splp', self.combat.guids.allocate(), caster_guid=11)

    def speeds(self):
        return self.hero.attributes.effective('speed'), self.movement.speed, self.movement.mapper.speed

    def test_speed_buff_sets_rounded_mover_speed_and_notifies_post_modify_value(self):
        start = len(self.combat.events)
        self.core.add_buff(self.hero, 1001111, self.spell, 0)
        self.assertEqual(self.speeds(), (48.6, 48.6, 48.6))
        self.combat.economy.flush_mods()
        frame = [args for name, args in events(self.combat, start) if name == 'NotifyCombineUnitMod'][-1]
        self.assertEqual(frame[0], [[11, [[14, [36000, 48600]]]]])
        self.core.del_buff(self.hero, 1001111)
        self.assertEqual(self.speeds(), (36.0, 36.0, 36.0))

    def test_soft_cap_and_soft_floor(self):
        self.core.attributes.modify(self.hero, 'speed', 'pct', 1.0, key='test')
        self.assertEqual(self.speeds()[1], 62.0)               # 72 -> 52 + 20 * 0.5
        self.core.attributes.modify(self.hero, 'speed', 'pct', 1.0, is_add=False, key='test')
        self.core.attributes.modify(self.hero, 'speed', 'pct', -0.5, key='slow')
        self.assertEqual(self.speeds()[1], 20.0)               # 18 -> 22 - 4 * 0.5

    def test_hero_without_lane_keeps_attribute_only(self):
        self.combat.runtime.unregister_lane(11)
        self.core.add_buff(self.hero, 1001111, self.spell, 0)
        self.assertEqual(self.speeds(), (48.6, 36.0, 36.0))

    def test_non_neutral_clock_refuses_before_mutation(self):
        self.hero.time_rate = .5
        before = self.speeds(), dict(self.core.heroes[11].buffs), len(self.combat.events)
        with self.assertRaises(UnsupportedCombat):
            self.core.attributes.modify(self.hero, 'speed', 'pct', .2, key='test')
        self.assertEqual((self.speeds(), dict(self.core.heroes[11].buffs), len(self.combat.events)), before)

    def test_kit_fountain_routes_damping_into_one_speed_owner(self):
        fountain = Fountain(self.hero.faction, 36)
        owner = self.core.speed.fountain_owner(11)
        start = len(self.combat.events)
        frames = fountain.update(self.movement, 200, speed_owner=owner)
        self.assertEqual([name for name, _ in frames], ['NotifyQuanshuiStatus'])
        self.assertEqual(self.movement.speed, 56.6)
        self.core.add_buff(self.hero, 1001111, self.spell, 0)
        self.assertEqual(self.movement.speed, 62.9)            # 36 * 2.05 = 73.8 -> soft cap
        self.core.del_buff(self.hero, 1001111)
        self.combat.economy.flush_mods()
        frame = [args for name, args in events(self.combat, start) if name == 'NotifyCombineUnitMod'][-1]
        self.assertEqual(frame[0], [[11, [[14, [36000, 56599]]]]])
        self.movement.x, self.movement.z = -400, -400
        fountain.update(self.movement, 900, speed_owner=owner)
        fountain.update(self.movement, 3900, speed_owner=owner)
        self.assertEqual(self.movement.speed, 48.6)            # ratio 0.5: 36 * 1.35
        fountain.update(self.movement, 6900, speed_owner=owner)
        # Source ``UpdateAttr`` also adds/subtracts pct floats, so a residue may remain;
        # ``round(speed, 2)`` gives the mover exactly 36.
        self.assertAlmostEqual(self.speeds()[0], 36.0, places=9)
        self.assertEqual(self.speeds()[1:], (36.0, 36.0))
        self.assertEqual(self.core.speed.fountain, {})

    def test_legacy_fountain_unchanged_without_owner(self):
        fountain = Fountain(self.hero.faction, 36)
        frames = fountain.update(self.movement, 200)
        self.assertEqual([name for name, _ in frames], ['NotifyQuanshuiStatus', 'NotifyCombineUnitMod'])
        self.assertAlmostEqual(self.movement.speed, 56.6)


if __name__ == '__main__':
    unittest.main()
