"""Source UnitLvlUp publication order on the existing economy growth path."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core


class LevelUpCallbacks(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]

    def tearDown(self):
        self.combat.close()

    def test_level_event_sees_growth_and_level_notification_before_spell_point(self):
        old_points, old_max = self.hero.spell_point, self.hero.max_health
        self.hero.level = 2
        calls = []
        self.core.subscribe(self.kit, 'ON_UNIT_LV_UP', 'level',
                            lambda: calls.append((self.hero.level, self.hero.spell_point,
                                                  self.hero.max_health, self.combat.events[-1][0])))
        self.combat.economy.unit_level_up(self.hero)
        self.assertEqual(calls, [(2, old_points, self.hero.max_health, 'NotifyUnitLevel')])
        self.assertGreater(self.hero.max_health, old_max)
        self.assertEqual(self.hero.spell_point, old_points + 1)

    def test_level_subscriber_can_install_and_expire_supported_buff(self):
        self.hero.level = 2
        self.core.subscribe(self.kit, 'ON_UNIT_LV_UP', 'level',
                            lambda: self.core.add_buff(self.hero, kit_core.GOHOME, None, 1000))
        start = len(self.combat.events)
        self.combat.economy.unit_level_up(self.hero)
        names = [name for name, _ in events(self.combat, start)]
        self.assertLess(names.index('NotifyUnitLevel'), names.index('NotifyAddBuff'))
        self.assertLess(names.index('NotifyAddBuff'), names.index('NotifySpellLvState'))
        self.assertIn(kit_core.GOHOME, self.kit.buffs)
        self.combat.tick = 1000
        self.core.advance(1000)
        self.assertNotIn(kit_core.GOHOME, self.kit.buffs)

    def test_each_level_in_one_exp_award_publishes_before_its_spell_point(self):
        from server.combat_gateway.match_economy import level_need
        start_points = self.hero.spell_point
        calls = []
        self.core.subscribe(self.kit, 'ON_UNIT_LV_UP', 'level',
                            lambda: calls.append((self.hero.level, self.hero.spell_point)))
        amount = level_need(1) + level_need(2)
        self.combat.economy.add_unit_exp(self.hero, amount)
        self.assertEqual(calls, [(2, start_points), (3, start_points + 1)])
        self.assertEqual(self.hero.spell_point, start_points + 2)

    def test_callback_exception_retains_growth_and_skips_spell_point(self):
        before, old_max = self.hero.spell_point, self.hero.max_health
        self.hero.level = 2
        def broken():
            raise RuntimeError('level callback failure')
        self.core.subscribe(self.kit, 'ON_UNIT_LV_UP', 'level', broken)
        with self.assertRaisesRegex(RuntimeError, 'level callback failure'):
            self.combat.economy.unit_level_up(self.hero)
        self.assertEqual(self.hero.spell_point, before)
        self.assertGreater(self.hero.max_health, old_max)
        self.assertEqual(self.combat.events[-1][0], 'NotifyUnitLevel')


if __name__ == '__main__':
    unittest.main()
