"""Source addition action through real damage, shield and structure owners."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_final_damage_impl2 import FinalDamage
from test_nonhero_spell_damage import NonheroDamage
from test_silenced_tower_impl2 import SilencedTower, fixture
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import attribute
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack
from test_kit_core_v2 import events
import addition_source_c3 as evidence


class AdditionAction(unittest.TestCase):
    setUp = FinalDamage.setUp
    sub = FinalDamage.sub

    def test_source_regenerates(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_same_type_addition_merges_after_shields_with_original_spell(self):
        self.core.add_buff(self.victim, 1001512, self.spell, 3000)
        self.sub(12, 'ON_TAKE_ATK_DAMAGE', lambda args: self.damage.addition_damage(
            dict(type=3, base=1000), self.attacker, self.spell, self.victim, 3, dmg_limit=25))
        before = self.victim.health
        made, _ = self.damage.deal_damage(dict(type=3, base=100, can_trigger_atk=True),
            self.attacker, self.spell, [self.victim])
        self.assertEqual(made, 125)
        self.assertEqual(before - self.victim.health, 125)

    def test_force_merge_changes_no_health_until_the_parent_hit(self):
        self.victim.extra_damage_list = []
        before = self.victim.health
        self.damage.addition_damage(dict(type=3, base=20), self.attacker, self.spell,
                                    self.victim, 1, is_force_merge=True)
        self.assertEqual(self.victim.extra_damage_list, [20])
        self.assertEqual(self.victim.health, before)

    def test_different_type_publishes_addition_observers_and_health_extra_info(self):
        seen = []
        self.sub(12, 'ON_TAKE_ADDITION_DAMAGE', lambda args: seen.append(dict(args)))
        before = self.victim.health
        extra = object()
        self.damage.addition_damage(dict(type=3, base=20), self.attacker, self.spell,
                                    self.victim, 1, extra_info=extra)
        self.assertEqual(before - self.victim.health, 20)
        self.assertEqual(len(seen), 1)
        self.assertIs(seen[0]['event_spell'], self.spell)
        self.assertIs(seen[0]['extra_info'], extra)
        self.assertFalse(self.combat.damage_batch[-1][6])

    def test_addition_source_does_not_forward_extra_info_to_calculation(self):
        seen = []
        self.sub(11, 'ON_FINAL_BEFORE_MAKE_DAMAGE', lambda args: seen.append(args['extra_info']))
        self.damage.addition_damage(dict(type=3, base=20), self.attacker, self.spell,
                                    self.victim, 1, extra_info=object())
        self.assertEqual(seen, [None])

    def test_unported_addition_flags_refuse_before_shields_health_or_events(self):
        for proto in (dict(type=3, base=20, can_dodge=True), dict(type=3, is_dot=1)):
            before = self.victim.health, len(self.combat.events)
            with self.assertRaises(UnsupportedCombat):
                self.damage.addition_damage(proto, self.attacker, self.spell, self.victim, 1)
            self.assertEqual((self.victim.health, len(self.combat.events)), before)


class AttackMagic(unittest.TestCase):
    setUp = NonheroDamage.setUp
    tearDown = NonheroDamage.tearDown
    soldier = NonheroDamage.soldier

    def test_actual_100101_attack_on_building_adds_source_magic_damage(self):
        target = self.combat.towers.target(24)
        self.spell = Spell(100101, 'atk1', self.combat.guids.allocate(), caster_guid=11)
        self.combat.kits.attributes.modify(self.hero, 'abt_power', 'val', 100)
        self.combat.kits.attributes.modify(self.hero, 'all_vamp', 'val', .5)
        before = target.health
        self.damage.deal_damage(self.spell.proto['damage'][0], self.hero, self.spell, [target])
        added = [row for row in self.combat.damage_batch if row[3] == 2]
        self.assertEqual(len(added), 1)
        self.assertGreater(added[0][4], 0)
        self.assertGreater(before - target.health, added[0][4])
        self.assertFalse(added[0][6])

    def test_actual_normal_attack_on_ordinary_soldier_has_no_magic_extra(self):
        soldier = self.soldier()
        self.combat.kits.attributes.modify(self.hero, 'abt_power', 'val', 100)
        spell = Spell(100101, 'atk1', self.combat.guids.allocate(), caster_guid=11)
        self.damage.deal_damage(spell.proto['damage'][0], self.hero, spell, [soldier])
        self.assertFalse(any(row[3] == 2 for row in self.combat.damage_batch))


class OrganicMagic(unittest.TestCase):
    setUp = SilencedTower.setUp

    def test_decoded_attack_on_building_produces_magic_addition_with_same_cast(self):
        self.combat.kits.attributes.modify(self.hero, 'abt_power', 'val', 100)
        self.assertTrue(send_attack(self.combat, self.movement, self.target)['queued'])
        fixture.advance(self.runtime, 400)
        hit = next(row for row in self.combat.attacks.results if row['event'] == 'hit')
        self.assertTrue(hit['applied'])
        self.assertFalse(hit.get('rejected', False))
        rows = [row for name, args in events(self.combat) if name == 'NotifyDamageList' for row in args[0]]
        self.assertEqual([row[3] for row in rows], [1, 2])
        self.assertFalse(rows[1][6])


del FinalDamage, NonheroDamage, SilencedTower

if __name__ == '__main__':
    unittest.main()
