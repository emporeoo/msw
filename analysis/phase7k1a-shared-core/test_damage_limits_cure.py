"""Source-ordered limits, cure critical roll sharing and cross-space healing gates."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match, events
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.combat_damage import UnsupportedCombat


class DamageLimitsCure(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match(False)
        self.core = self.combat.enable_kits(seed=0)
        self.damage = KitDamage(self.core)
        self.caster, self.target = self.combat.heroes[11], self.combat.heroes[16]
        self.spell = Spell(100121, 'spl2', 999)

    def tearDown(self):
        self.combat.close()

    def test_damage_limits_order_before_ratios_and_extra(self):
        self.core.attributes.modify(self.caster, 'all_damage_ratio', 'val', .5)
        proto = dict(type=3, base=100, max=70, min=80, max_hero=60, min_hero=75)
        made, origin = self.damage.deal_damage(proto, self.caster, self.spell, [self.target], base_ratio=.5, extra=5)
        self.assertEqual((made, origin), (40, 40))
        proto['type'] = 1
        made, origin = self.damage.deal_damage(proto, self.caster, self.spell, [self.target], base_ratio=.5, extra=5)
        self.assertEqual(origin, 60)
        self.assertEqual(made, int(60 * (1 - self.target.armor / (500 + self.target.armor))))

    def test_nonpositive_limits_ignored_and_level_lambda_limit(self):
        proto = dict(type=3, base=100, max=-3, min=0, max_hero={'lambda': 'lambda level: 10 * level'})
        made, origin = self.damage.deal_damage(proto, self.caster, self.spell, [self.target])
        self.assertEqual((made, origin), (10, 10))

    def test_cure_cap_precedes_extra_pct_and_single_shared_critical_roll(self):
        self.core.attributes.modify(self.caster, 'crit', 'val', 1)
        for unit in (self.caster, self.target):
            unit.health -= 500
        start = len(self.combat.events)
        made, origin = self.damage.deal_cure(dict(type=5, base=100, max=30, cure_can_crit=True),
            self.caster, self.spell, [self.caster, self.target], extra=10, pct=.5)
        self.assertEqual((made, origin, self.core.random.draws), (80, 40, 1))
        packets = [args for name, args in events(self.combat, start) if name == 'NotifyUnitCure']
        self.assertEqual([row[2:5] for row in packets], [[40, True, True], [40, True, True]])

    def test_cross_space_cure_keeps_origin_but_does_not_heal_or_notify(self):
        self.target.health -= 100
        self.target.in_different_space = 1
        before = self.target.health, len(self.combat.events)
        made, origin = self.damage.deal_cure(dict(type=5, base=50), self.caster, self.spell, [self.target])
        self.assertEqual((made, origin), (0, 50))
        self.assertEqual((self.target.health, len(self.combat.events)), before)

    def test_cure_hook_refusal_before_shared_roll_and_empty_target_no_draw(self):
        proto = dict(type=5, base=50, cure_can_crit=True)
        self.assertEqual(self.damage.deal_cure(proto, self.caster, self.spell, []), (0, 0))
        self.core.subscribe(self.core.heroes[11], 'ON_CURE_CRIT', 'x', lambda **_: None)
        before = self.caster.health, len(self.combat.events)
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_cure(proto, self.caster, self.spell, [self.caster])
        self.assertEqual(self.core.random.draws, 0)
        self.assertEqual((self.caster.health, len(self.combat.events)), before)


if __name__ == '__main__':
    unittest.main()
