"""Source ``_CheckCanImmune`` branches, ``CalcAttackerVamp`` and ``CalcVictimInherentShield``."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.hero_attributes import AttrMod
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.tests.test_selection_accept import unpack

PHYSIC, MAGIC, REAL = 1, 2, 3


class ImmunityVampShield(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.damage = KitDamage(self.combat.kits)
        self.hero, self.victim = self.combat.heroes[11], self.combat.heroes[16]
        self.spell = Spell(100121, 'spl2', 999)

    def tearDown(self):
        self.combat.close()

    def attribute(self, unit, name, **fields):
        unit.attributes.mods[name] = AttrMod(**fields)

    def test_magic_and_true_immunity_skip_only_their_own_damage_type(self):
        self.victim.immune_magic = True
        before = self.victim.health, len(self.combat.events)
        self.assertEqual(self.damage.deal_damage(dict(type=MAGIC, base=500), self.hero, self.spell,
                                                [self.victim]), (0, 0))
        self.assertEqual((self.victim.health, len(self.combat.events)), before)
        # A PHYSIC row on the same victim is not blocked by MAG_DAMAGE immunity.
        made, _ = self.damage.deal_damage(dict(type=PHYSIC, base=500), self.hero, self.spell, [self.victim])
        self.assertGreater(made, 0)
        self.victim.health = self.victim.max_health
        self.victim.immune_true_damage = True
        before = self.victim.health
        self.assertEqual(self.damage.deal_damage(dict(type=REAL, base=500), self.hero, self.spell,
                                                [self.victim]), (0, 0))
        self.assertEqual(self.victim.health, before)
        # MAGIC immunity was cleared, so a MAGIC row now applies.
        self.victim.immune_magic = False
        self.assertGreater(self.damage.deal_damage(dict(type=MAGIC, base=500), self.hero, self.spell,
                                                   [self.victim])[0], 0)

    def test_global_gates_precede_the_per_type_immunity(self):
        self.victim.immune_magic = True
        for name in ('invincible', 'immune_damage'):
            setattr(self.victim, name, True)
            try:
                self.assertEqual(self.damage.deal_damage(dict(type=MAGIC, base=500), self.hero,
                                                        self.spell, [self.victim]), (0, 0))
            finally:
                setattr(self.victim, name, False)

    def test_building_attacker_ignores_ordinary_immunity_but_refuses_tower_lifecycle(self):
        base = self.damage.physical_attack(self.hero, self.victim, 500, building=True)
        self.victim.immune_physical = True
        self.assertEqual(self.damage.physical_attack(self.hero, self.victim, 500, building=True), base)
        self.assertEqual(self.damage.physical_attack(self.hero, self.victim, 500), 0)
        self.victim.immune_tower = True
        with self.assertRaises(UnsupportedCombat):
            self.damage.physical_attack(self.hero, self.victim, 500, building=True)

    def test_physical_vampire_cure_uses_damage_dealt_and_spends_no_extra_draw(self):
        self.attribute(self.hero, 'phy_vamp', val=.1)
        before = self.hero.health = self.hero.max_health - 1000
        draws = self.combat.kits.random.draws
        start = len(self.combat.events)
        made, _ = self.damage.deal_damage(dict(type=PHYSIC, base=1000, is_aoe=False),
                                          self.hero, self.spell, [self.victim])
        self.assertEqual(self.combat.kits.random.draws, draws)
        cure = made * .1 * self.combat.kits.attributes.model(self.hero, 'heal_factor').result
        self.assertAlmostEqual(self.hero.health - before, cure)
        frames = [unpack(frame) for name, frame in self.combat.events[start:] if name == 'NotifyUnitCure']
        self.assertEqual(frames[-1][1:], [int(self.hero.health), int(cure), True, False, 259])

    def test_all_vamp_adds_to_the_type_rate_and_magic_uses_spell_vamp(self):
        self.attribute(self.hero, 'all_vamp', val=.05)
        self.hero.health = self.hero.max_health - 1000
        before = self.hero.health
        made, _ = self.damage.deal_damage(dict(type=PHYSIC, base=1000, is_aoe=False),
                                          self.hero, self.spell, [self.victim])
        self.assertGreater(made, 0)
        # ``all_vamp`` alone applies to every damage type, including PHYSIC with no phy_vamp.
        self.assertGreater(self.hero.health, before)
        self.victim.health = self.victim.max_health
        self.hero.health = self.hero.max_health - 1000
        self.attribute(self.hero, 'spell_vamp', val=.2)
        before = self.hero.health
        made, _ = self.damage.deal_damage(dict(type=MAGIC, base=1000, is_aoe=False),
                                          self.hero, self.spell, [self.victim])
        self.assertGreater(made, 0)
        self.assertGreater(self.hero.health, before)

    def test_vamp_type_key_overrides_the_damage_type_rate(self):
        self.attribute(self.hero, 'atk_vamp', val=.5)
        self.attribute(self.hero, 'phy_vamp', val=.01)
        self.hero.health = self.hero.max_health - 1000
        before = self.hero.health
        made, _ = self.damage.deal_damage(dict(type=PHYSIC, base=1000, is_aoe=False, vamp_type='atk_vamp'),
                                          self.hero, self.spell, [self.victim])
        self.assertAlmostEqual(self.hero.health - before, made * .5)

    def test_aoe_attenuation_constant_stays_fail_closed_but_non_aoe_works(self):
        self.attribute(self.hero, 'phy_vamp', val=.1)
        before = self.victim.health, self.hero.health, len(self.combat.events)
        # ``is_aoe`` defaults to True, and ``lifesteal_aoe_attenuation`` is not a pinned
        # source in this phase, so the scaled branch must refuse before health changes.
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_damage(dict(type=PHYSIC, base=1000), self.hero, self.spell, [self.victim])
        self.assertEqual((self.victim.health, self.hero.health, len(self.combat.events)), before)
        made, _ = self.damage.deal_damage(dict(type=PHYSIC, base=1000, is_aoe=False),
                                          self.hero, self.spell, [self.victim])
        self.assertGreater(made, 0)

    def test_building_victim_and_normal_range_subtype_are_vampire_exempt(self):
        self.attribute(self.hero, 'all_vamp', val=.5)
        self.hero.health = self.hero.max_health - 1000
        building = type('Building', (), dict(guid=77, unit_type=6, is_dead=False))()
        self.assertEqual(self.damage.vamp_rate(self.hero, building, self.spell, PHYSIC, {}, None), 0)
        before = self.hero.health
        self.assertEqual(self.damage.vamp_rate(self.hero, self.victim, self.spell, PHYSIC, {},
                                               7), 0)
        self.assertEqual(self.hero.health, before)

    def test_inherent_shield_spends_resource_before_health(self):
        self.combat.kits.attributes.modify(self.victim, 'max_res', 'val', 10000)
        self.victim.res_type = 5
        self.victim.resource = 3000
        before = self.victim.health
        made, _ = self.damage.deal_damage(dict(type=REAL, base=1000), self.hero, self.spell, [self.victim])
        # ``resource > damage`` leaves health untouched but still spends the damage from
        # the pool (``ModifyUnitResource(victim, -damage)`` clamps at zero).
        self.assertEqual((made, self.victim.health, self.victim.resource), (0, before, 2000))
        self.victim.health = self.victim.max_health
        self.victim.resource = 500
        made, _ = self.damage.deal_damage(dict(type=REAL, base=1000), self.hero, self.spell, [self.victim])
        self.assertEqual(self.victim.resource, 0)
        self.assertEqual(before - self.victim.health, made)
        self.assertEqual(made, 1000 - 500)

    def test_inherent_shield_is_inert_for_other_resource_types_and_dead_victims(self):
        self.combat.kits.attributes.modify(self.victim, 'max_res', 'val', 10000)
        self.victim.resource = 3000
        for res_type in (0, 1, 2, 3, 4, 6):
            self.victim.res_type = res_type
            before = self.victim.health
            self.damage.deal_damage(dict(type=REAL, base=100), self.hero, self.spell, [self.victim])
            self.assertEqual(before - self.victim.health, 100)
            self.assertEqual(self.victim.resource, 3000)
            self.victim.health = self.victim.max_health
        self.victim.res_type = 5
        self.victim.is_dead = True
        try:
            self.assertEqual(self.damage.inherent_shield(self.victim, 100), 100)
            self.assertEqual(self.victim.resource, 3000)
        finally:
            self.victim.is_dead = False

    def test_inherent_shield_spends_at_most_the_available_pool(self):
        # ``ModifyUnitResource`` clamps, so a large hit drains the pool without going
        # negative; only the overflow above the pool reaches health.
        self.combat.kits.attributes.modify(self.victim, 'max_res', 'val', 5000)
        self.victim.res_type, self.victim.resource = 5, 5000
        self.assertEqual(self.damage.inherent_shield(self.victim, 100), 0)
        self.assertEqual(self.victim.resource, 4900)

    def test_vampire_cure_respects_heal_factor_and_skips_dead_or_zero(self):
        self.attribute(self.victim, 'heal_factor', val=.5)
        self.victim.health = 100
        self.assertAlmostEqual(self.damage.vampire_cure(self.victim, 100), 50)
        self.victim.health = 100
        self.assertEqual(self.damage.vampire_cure(self.victim, 0), 0)
        self.victim.is_dead = True
        try:
            self.assertEqual(self.damage.vampire_cure(self.victim, 100), 0)
        finally:
            self.victim.is_dead = False

    def test_critical_damage_reaches_the_wire_flag_and_non_critical_does_not(self):
        proto = dict(type=PHYSIC, base=500, can_crit=True)
        start = len(self.combat.events)
        self.damage.deal_damage(proto, self.hero, self.spell, [self.victim])
        self.combat._flush_damage()
        frames = [(name, unpack(frame)) for name, frame in self.combat.events[start:]]
        batch = next(frame for name, frame in frames if name == 'NotifyDamageList')
        # ``NotifyDamageList`` args are (damage_list, health_list, opcode); each damage row is
        # (attacker, victim, health, type, damage, is_crit, hit_flash, touch_shield, show_text).
        self.assertIs(batch[0][0][5], False)
        self.victim.health = self.victim.max_health
        start = len(self.combat.events)
        self.damage.deal_damage(dict(proto, can_crit=False), self.hero, self.spell, [self.victim],
                                force_crit=True)
        self.combat._flush_damage()
        frames = [(name, unpack(frame)) for name, frame in self.combat.events[start:]]
        batch = next(frame for name, frame in frames if name == 'NotifyDamageList')
        self.assertIs(batch[0][0][5], True)


if __name__ == '__main__':
    unittest.main()
