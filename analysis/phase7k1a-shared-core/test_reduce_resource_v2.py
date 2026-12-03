"""``Action_ReduceResource`` (``EDamageType.REDUCE_MANA``) arithmetic and refusals."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage


def lam(text):
    return {'lambda': text}


class ReduceResource(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.damage = KitDamage(self.combat.kits)
        self.hero, self.victim = self.combat.heroes[11], self.combat.heroes[16]
        self.spell = Spell(100121, 'spl2', 999)
        self.victim.mana = 200

    def tearDown(self):
        self.combat.close()

    def test_mana_reduction_uses_the_bonus_pipeline_and_clamps(self):
        proto = dict(type=4, base=lam('lambda level: 50'))
        made, origin = self.damage.deal_damage(proto, self.hero, self.spell, [self.victim])
        self.assertEqual((made, origin), (50, 50))
        self.assertEqual(self.victim.mana, 150)

    def test_max_limit_and_extra_and_pct_follow_the_cure_order(self):
        proto = dict(type=4, base=lam('lambda level: 100'), max=lam('lambda level: 60'))
        made, origin = self.damage.deal_damage(proto, self.hero, self.spell, [self.victim],
                                               base_ratio=0.5, extra=10)
        # ``min(bonus, max)`` then ``(value + extra) * pct`` = (60 + 10) * 0.5.
        self.assertEqual((made, origin), (35.0, 35.0))
        self.assertEqual(self.victim.mana, 165.0)

    def test_reduction_clamps_at_zero_and_publishes_mana(self):
        proto = dict(type=4, base=lam('lambda level: 9999'))
        start = len(self.combat.events)
        made, origin = self.damage.deal_damage(proto, self.hero, self.spell, [self.victim])
        self.assertEqual((made, origin), (9999, 9999))
        self.assertEqual(self.victim.mana, 0)
        self.assertEqual([name for name, _ in self.combat.events[start:]], ['NotifyUnitMana'])

    def test_zero_reduction_is_a_noop(self):
        proto = dict(type=4, base=lam('lambda level: 0'))
        start = len(self.combat.events)
        self.assertEqual(self.damage.deal_damage(proto, self.hero, self.spell, [self.victim]), (0, 0))
        self.assertEqual((self.victim.mana, len(self.combat.events)), (200, start))

    def test_empty_target_list_returns_zero_without_side_effects(self):
        proto = dict(type=4, base=lam('lambda level: 100'))
        start = len(self.combat.events)
        self.assertEqual(self.damage.deal_damage(proto, self.hero, self.spell, []), (0, 0))
        self.assertEqual(len(self.combat.events), start)

    def test_mana_zero_callback_runs_only_when_reduction_reaches_zero(self):
        calls = []
        self.combat.kits.subscribe(self.combat.kits.heroes[11], 'ON_MANA_ZERO', 'x',
                                   lambda: calls.append(self.hero.mana))
        self.hero.mana = 200
        proto = dict(type=4, base=lam('lambda level: 100'))
        self.assertEqual(self.damage.deal_damage(proto, self.hero, self.spell, [self.hero]), (100, 100))
        self.assertEqual((self.hero.mana, calls), (100, []))
        self.damage.deal_damage(proto, self.hero, self.spell, [self.hero])
        self.assertEqual((self.hero.mana, calls), (0, [0]))

    def test_non_hero_target_refuses_before_reduction(self):
        soldier = type('Soldier', (), dict(guid=99, is_dead=False, mana=100))()
        proto = dict(type=4, base=lam('lambda level: 100'))
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(proto, self.hero, self.spell, [soldier])
        self.assertEqual(soldier.mana, 100)

    def test_card_rage_stays_fail_closed(self):
        proto = dict(type=10, base=lam('lambda level: 100'))
        before = self.victim.mana, len(self.combat.events)
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(proto, self.hero, self.spell, [self.victim])
        self.assertEqual((self.victim.mana, len(self.combat.events)), before)


if __name__ == '__main__':
    unittest.main()
