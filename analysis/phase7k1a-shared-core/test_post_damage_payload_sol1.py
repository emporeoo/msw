"""Source event arguments through actual spell and decoded ordinary-attack consumers."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase7k2-roster-shell'))
import post_damage_source_sol1 as evidence
import test_roster_runtime as roster_fixture
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.combat_damage import ActionContext, UnsupportedCombat
from server.combat_gateway.tests.test_phase7h2_hero_combat import organic, send_attack, at


class PostDamagePayload(unittest.TestCase):
    def setUp(self):
        self.combat = roster_fixture.combat_for([1001, 1001])
        self.combat.enable_kits()
        self.core = self.combat.kits
        self.attacker, self.victim = self.combat.heroes.values()
        self.spell = Spell(100121, 'spl2', self.combat.guids.allocate(), caster_guid=11)
        self.seen = []
        for guid, event in ((11, 'ON_MAKE_DAMAGE'), (12, 'ON_TAKE_DAMAGE')):
            self.core.subscribe(self.core.heroes[guid], event, 'payload',
                                lambda side=guid, **args: self.seen.append((side, args)))

    def tearDown(self):
        self.combat.close()

    def hit(self, amount):
        KitDamage(self.core).deal_damage(dict(type=3, base=amount), self.attacker,
                                        self.spell, [self.victim])
        return self.seen[-1][1]

    def test_source_record_regenerates(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_both_parties_receive_all13_source_arguments_in_order(self):
        args = self.hit(100)
        self.assertEqual([side for side, _ in self.seen], [11, 12])
        self.assertEqual(set(args), set(evidence.derive()['event_arguments']))
        self.assertEqual(self.seen[0][1], args)
        self.assertIs(args['event_spell'], self.spell)
        self.assertFalse(args['event_is_debuff'])
        self.assertFalse(args['weather_dot'])
        self.assertIsNone(args['extra_info'])

    def test_absorption_floor_and_overkill_keep_distinct_source_amounts(self):
        self.victim.res_type = 5
        self.core.attributes.modify(self.victim, 'max_res', 'val', 50)
        self.victim.resource = 50
        self.victim.immune_health_pct = .3
        self.victim.health = self.victim.max_health * .3 + 1
        args = self.hit(100)
        self.assertEqual(args['event_damage_without_shield'], 100)
        self.assertEqual(args['event_real_damage'], 50)
        self.assertEqual(args['event_health_reduce'], 1)
        self.victim.immune_health_pct = 0
        self.victim.health = 1
        args = self.hit(100)
        self.assertEqual(args['event_real_damage'], 100)
        self.assertEqual(args['event_health_reduce'], 100)
        self.assertEqual(self.victim.health, 0)

    def test_default_subtype_none_is_preserved(self):
        self.assertIsNone(self.hit(1)['event_sub_type'])

    def test_incomplete_or_mismatched_source_context_refuses_before_hp_change(self):
        context = ActionContext(self.attacker, self.spell.spell_id, 2, False, False,
                                'source event test', self.spell.guid, 'spell')
        before = self.victim.health, len(self.combat.events)
        for value in (None, -1, float('nan')):
            with self.subTest(unshielded=value):
                with self.assertRaises(UnsupportedCombat):
                    self.combat._apply_health(context, self.victim, 1, 3, True, True,
                        source_spell=self.spell, damage_without_shield=value)
                self.assertEqual((self.victim.health, len(self.combat.events)), before)
        self.spell.guid += 1
        with self.assertRaises(UnsupportedCombat):
            self.combat._apply_health(context, self.victim, 1, 3, True, True,
                source_spell=self.spell, damage_without_shield=1)
        self.assertEqual((self.victim.health, len(self.combat.events)), before)

    def test_decoded_ordinary_attack_carries_its_real_cast_identity(self):
        combat, runtime, hero, target, movement = organic()
        try:
            combat.enable_kits()
            seen = []
            combat.kits.subscribe(combat.kits.heroes[11], 'ON_MAKE_DAMAGE', 'payload',
                                  lambda **args: seen.append(args))
            self.assertTrue(send_attack(combat, movement, target)['queued'])
            at(runtime, 400)
            result = next(row for row in combat.attacks.results if row['event'] == 'hit')
            self.assertFalse(result.get('rejected'), result)
            self.assertTrue(seen)
            spell = seen[0]['event_spell']
            self.assertEqual((spell.spell_id, spell.slot, spell.caster_guid), (100101, 'atk1', hero.guid))
            self.assertEqual(spell.guid, result['cast_guid'])
            self.assertEqual(set(seen[0]), set(evidence.derive()['event_arguments']))
        finally:
            combat.close()


if __name__ == '__main__':
    unittest.main()
