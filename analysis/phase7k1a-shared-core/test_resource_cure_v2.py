"""Mana and resource cure source branches; no ability is newly exposed."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match, events
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.combat_damage import UnsupportedCombat


class ResourceCure(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match(False)
        self.core = self.combat.enable_kits(seed=7)
        self.hero = self.combat.heroes[11]
        self.spell = Spell(100121, 'spl2', 999)
        self.damage = KitDamage(self.core)

    def tearDown(self):
        self.combat.close()

    def test_mana_factor_cap_and_no_notification_when_full(self):
        self.hero.mana -= 100
        self.core.attributes.modify(self.hero, 'mana_heal_factor', 'val', .5)
        start = len(self.combat.events)
        made, origin = self.damage.deal_damage(dict(type=6, base=80, max=40), self.hero, self.spell, [self.hero], extra=10)
        self.assertEqual((made, origin), (75, 50))
        self.assertEqual(events(self.combat, start)[0][0], 'NotifyUnitMana')
        made, _ = self.damage.deal_cure(dict(type=6, base=100), self.hero, self.spell, [self.hero])
        self.assertEqual((made, self.hero.mana), (25, self.hero.max_mana))
        start = len(self.combat.events)
        self.assertEqual(self.damage.deal_cure(dict(type=6, base=100), self.hero, self.spell, [self.hero]), (0, 100))
        self.assertEqual(len(self.combat.events), start)

    def test_mana_dead_gate_and_action_roll_consumed_without_mana_crit_multiplier(self):
        self.hero.mana -= 100
        self.core.attributes.modify(self.hero, 'crit', 'val', 1)
        made, _ = self.damage.deal_cure(dict(type=6, base=20, cure_can_crit=True), self.hero, self.spell, [self.hero])
        self.assertEqual((made, self.core.random.draws), (20, 1))
        self.hero.is_dead = True
        before = self.hero.mana, len(self.combat.events)
        self.assertEqual(self.damage.deal_cure(dict(type=6, base=20), self.hero, self.spell, [self.hero]), (0, 20))
        self.assertEqual((self.hero.mana, len(self.combat.events)), before)

    def test_resource_cure_ignores_death_and_clamps_with_notification(self):
        self.core.attributes.modify(self.hero, 'max_res', 'val', 100)
        self.hero.resource, self.hero.is_dead = 80, True
        start = len(self.combat.events)
        made, origin = self.damage.deal_cure(dict(type=8, base=50), self.hero, self.spell, [self.hero])
        self.assertEqual((made, origin, self.hero.resource), (20, 50, 100))
        self.assertEqual(events(self.combat, start)[0][0], 'NotifyUnitResource')
        self.assertEqual(self.combat.economy.modify_resource(self.hero, -10), 0)
        self.assertEqual(self.hero.resource, 100)
        self.assertEqual(self.damage.deal_cure(dict(type=8, base=-20), self.hero, self.spell, [self.hero]), (-20, -20))
        self.assertEqual(self.hero.resource, 80)

    def test_resource_cure_publishes_after_roll_and_resource_change(self):
        self.core.attributes.modify(self.hero, 'max_res', 'val', 100)
        self.hero.resource = 0
        calls = []
        self.core.subscribe(self.core.heroes[11], 'ON_RESOURCE_CHANGE', 'x',
                            lambda **args: calls.append((args, self.hero.resource, self.core.random.draws)))
        self.assertEqual(self.damage.deal_cure(dict(type=8, base=50, cure_can_crit=True),
                                              self.hero, self.spell, [self.hero]), (50, 50))
        self.assertEqual(calls, [(dict(old_value=0, new_value=50), 50, 1)])

    def test_signed_mana_cure_and_direct_modifier_publish_zero_callbacks(self):
        self.hero.mana = 5
        self.core.attributes.modify(self.hero, 'mana_heal_factor', 'val', -2)
        self.assertEqual(self.hero.attributes.effective('mana_heal_factor'), -1)
        calls = []
        self.core.subscribe(self.core.heroes[11], 'ON_MANA_ZERO', 'x', lambda: calls.append(self.hero.mana))
        self.assertEqual(self.damage.deal_cure(dict(type=6, base=10, cure_can_crit=True),
                                              self.hero, self.spell, [self.hero]), (-10, 10))
        self.combat.economy.modify_mana(self.hero, -10)
        self.assertEqual((self.hero.mana, calls, self.core.random.draws), (0, [0, 0], 1))


if __name__ == '__main__':
    unittest.main()
