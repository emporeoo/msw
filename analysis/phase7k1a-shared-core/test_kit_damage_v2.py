"""7K-1A spell damage/cure pipeline against real 1001 spl2 rows (source arithmetic by hand).

Unaccepted C test successor v2: ``can_crit`` critical hits are now ported, so the original
assertion that a ``can_crit`` row must refuse is superseded. The original
``test_kit_damage.py`` is preserved unchanged on disk.
"""
import importlib.util
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.hero_attributes import AttrMod
from server.combat_gateway.tests.test_selection_accept import unpack


def kit_damage_kit_attr(**values):
    """Build a source ``ModComplexType`` row for one attribute (``org``/``val``/``pct``)."""
    model = AttrMod()
    for name, value in values.items():
        setattr(model, name, value)
    return model


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fixture = load('k1a_damage_fixture', ROOT / 'analysis/phase7i1-tower-combat/fixture.py')
SPL2 = kit_core.SPELLS[100121]


class KitDamageTests(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = fixture.full_match()
        self.core = self.combat.enable_kits()
        self.damage = kit_damage.KitDamage(self.core)
        self.caster, self.victim = self.combat.heroes[11], self.combat.heroes[16]
        self.spell = kit_core.Spell(100121, 'spl2', self.combat.guids.allocate())

    def tearDown(self):
        self.combat.close()

    def test_lambda_evaluator_is_arithmetic_only(self):
        self.assertEqual(kit_damage.evaluate({'lambda': 'lambda level: 9 * (0.7025 + 0.0175 * (2 * level - 3))'}, 1),
                         9 * (0.7025 + 0.0175 * (2 * 1 - 3)))
        self.assertEqual(kit_damage.evaluate(37.5, 0), 37.5)
        for text in ('lambda level: __import__("os")', 'lambda a, b: a', 'lambda level: level.x'):
            with self.assertRaises(UnsupportedCombat):
                kit_damage.evaluate({'lambda': text}, 1)

    def test_spl2_physical_hit_follows_source_arithmetic(self):
        ad = self.caster.attributes.effective('atk_damage')
        health = self.victim.attributes.effective('max_health')
        armor = self.victim.attributes.effective('phy_armor')
        raw = 50 + 0.45 * ad + 0.04 * health
        expected = max(int(raw * (1 - armor / (500.0 + armor))), 1)
        before = self.victim.health
        start = len(self.combat.events)
        made, origin = self.damage.deal_damage(SPL2['damage'][0], self.caster, self.spell, [self.victim])
        self.assertEqual(made, expected)
        self.assertAlmostEqual(origin, raw)
        self.assertEqual(before - self.victim.health, expected)
        self.assertEqual(self.combat.damage_batch[-1][:5], (11, 16, 0, 1, expected))
        vision = [(name, unpack(frame)) for name, frame in self.combat.events[start:] if name == 'NotifyVisionBlown']
        self.assertEqual(vision[0][1][1:], [2, vision[0][1][2], 2000, 238])

    def test_spl2_self_cure_uses_attack_bonus_and_clamps(self):
        ad = self.caster.attributes.effective('atk_damage')
        self.caster.health = self.caster.max_health - 1000
        start = len(self.combat.events)
        made, origin = self.damage.deal_cure(SPL2['damage'][2], self.caster, self.spell, [self.caster])
        cure = 40 + 0.3 * ad
        self.assertAlmostEqual(origin, cure)
        self.assertAlmostEqual(made, cure)
        frame = unpack(self.combat.events[start][1])
        self.assertEqual(frame[1:], [int(self.caster.health), int(cure), True, False, 259])
        self.caster.health = self.caster.max_health - 5
        made, _ = self.damage.deal_cure(SPL2['damage'][2], self.caster, self.spell, [self.caster])
        self.assertEqual((made, self.caster.health), (5, self.caster.max_health))

    def test_unported_rows_and_victims_fail_closed(self):
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(dict(SPL2['damage'][0], can_dodge=True), self.caster, self.spell, [self.victim])
        # ``REDUCE_MANA`` (4) is now implemented; ``CARD_RAGE`` (10) has no modelled match
        # resource, and ``DEATH_ENERGY`` (9) is unported.
        for kind in (9, 10):
            with self.subTest(kind=kind):
                with self.assertRaises(UnsupportedCombat):
                    self.damage.deal_damage(dict(type=kind), self.caster, self.spell, [self.victim])
        soldier = type('Soldier', (), dict(guid=99, is_dead=False, invincible=False, immune_damage=False))()
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(SPL2['damage'][0], self.caster, self.spell, [soldier])
        self.core.subscribe(self.core.heroes[11], 'ON_BEFORE_MAKE_DAMAGE', 'x', lambda **_: None)
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(SPL2['damage'][0], self.caster, self.spell, [self.victim])

    def test_can_crit_row_now_rolls_once_and_uses_crit_bonus(self):
        proto = dict(SPL2['damage'][0], can_crit=True)
        ad = self.caster.attributes.effective('atk_damage')
        health = self.victim.attributes.effective('max_health')
        armor = self.victim.attributes.effective('phy_armor')
        raw = 50 + 0.45 * ad + 0.04 * health
        before = self.victim.health
        made, _ = self.damage.deal_damage(proto, self.caster, self.spell, [self.victim])
        # ``crit`` has no modifier row on the 1001 template, so the default 0 chance still
        # consumes exactly one draw and cannot pass ``odds >= Uniform(0, 1)``.
        self.assertEqual(self.core.random.draws, 1)
        self.assertEqual(made, max(int(raw * (1 - armor / (500.0 + armor))), 1))
        self.assertEqual(before - self.victim.health, made)
        # A pre-rolled ``is_normal_crit`` (``CalcSpellCrit``) is consumed, not re-rolled.
        self.victim.health = self.victim.max_health
        self.spell.is_normal_crit = True
        made, _ = self.damage.deal_damage(proto, self.caster, self.spell, [self.victim])
        self.assertEqual(self.core.random.draws, 1)
        bonus = kit_damage.attribute(self.caster, 'crit_bonus')
        self.assertEqual(bonus, 2.0)
        self.assertEqual(made, max(int(int(raw * bonus) * (1 - armor / (500.0 + armor))), 1))
        self.assertIsNone(self.spell.is_normal_crit)

    def test_calc_spell_crit_is_tri_state_and_skips_incapable_rows(self):
        proto = dict(SPL2['damage'][0], can_crit=True)
        self.caster.attributes.mods['crit'] = AttrMod(org=0.0)
        self.assertFalse(self.damage.calc_spell_crit(self.caster, self.spell, proto))
        self.assertIs(self.spell.is_normal_crit, False)
        self.caster.attributes.mods['crit'] = AttrMod(org=1.0)
        self.assertTrue(self.damage.calc_spell_crit(self.caster, self.spell, proto))
        self.assertIs(self.spell.is_normal_crit, True)
        draws = self.core.random.draws
        self.assertFalse(self.damage.calc_spell_crit(self.caster, self.spell, dict(proto, can_crit=False)))
        self.assertIs(self.spell.is_normal_crit, False)
        self.assertEqual(self.core.random.draws, draws)

    def test_lethal_spell_damage_goes_through_accepted_death_path(self):
        self.victim.health = 1
        self.damage.deal_damage(SPL2['damage'][0], self.caster, self.spell, [self.victim])
        self.assertEqual(self.victim.health, 0)
        self.assertEqual(self.combat.death_queue[-1][1], self.victim)


if __name__ == '__main__':
    unittest.main()
