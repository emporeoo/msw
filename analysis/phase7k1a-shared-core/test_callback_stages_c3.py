"""Source critical/attack/health/cure stages and actual organic attack integration."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_final_damage_impl2 import FinalDamage
from test_late_organic_impl2 import OrganicLateDamage
from test_kit_core_v2 import events
from server.combat_gateway.hero_attributes import AttrMod
from server.combat_gateway.combat_damage import UnsupportedCombat
import callback_stages_c3 as evidence


class CallbackStages(unittest.TestCase):
    setUp = FinalDamage.setUp
    sub = FinalDamage.sub

    def hit(self, **proto):
        return self.damage.deal_damage(dict(type=3, base=100, **proto),
            self.attacker, self.spell, [self.victim])

    def test_source_contracts_regenerate(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_critical_events_follow_beforetake_and_precede_defense(self):
        seen = []
        for guid, event in ((12, 'ON_BEFORE_TAKE_DAMAGE'), (11, 'ON_MAKE_CRIT'),
                            (12, 'ON_TAKE_CRIT'), (12, 'ON_DAMAGE_BEFORE_MOD_HEALTH')):
            self.sub(guid, event, lambda args, event=event: seen.append((event, dict(args))))
        self.spell.is_normal_crit = True
        self.hit()
        self.assertEqual([event for event, _ in seen], ['ON_BEFORE_TAKE_DAMAGE',
            'ON_MAKE_CRIT', 'ON_TAKE_CRIT', 'ON_DAMAGE_BEFORE_MOD_HEALTH'])
        self.assertEqual(seen[1][1]['event_damage'], 200)
        self.assertFalse(seen[1][1]['event_is_trigger_atk'])
        self.assertIs(seen[1][1]['event_spell'], self.spell)

    def test_attack_addition_bypasses_shields_but_does_not_increase_vamp(self):
        self.core.add_buff(self.victim, 1001512, self.spell, 3000)
        self.attacker.attributes.mods['all_vamp'] = AttrMod(org=.3)
        self.attacker.health -= 200
        self.sub(12, 'ON_TAKE_ATK_DAMAGE',
                 lambda args: self.victim.extra_damage_list.append(25))
        before = self.attacker.health, self.victim.health
        made, origin = self.hit(can_trigger_atk=True, is_aoe=False)
        self.assertEqual((made, origin), (25, 100))
        self.assertEqual(before[1] - self.victim.health, 25)
        self.assertEqual(self.attacker.health - before[0], 30)

    def test_normal_and_secondary_attack_event_sets_are_distinct(self):
        for subtype, expected in ((None, ['ON_ATK_DAMAGE', 'ON_ATK_EFFECT_DAMAGE', 'ON_TAKE_ATK_DAMAGE']),
                                  (7, ['ON_ATK_DAMAGE_OTHERS', 'ON_TAKE_ATK_DAMAGE'])):
            seen = []
            for guid, event in ((11, 'ON_ATK_DAMAGE'), (11, 'ON_ATK_EFFECT_DAMAGE'),
                                (11, 'ON_ATK_DAMAGE_OTHERS'), (12, 'ON_TAKE_ATK_DAMAGE')):
                self.sub(guid, event, lambda args, event=event: seen.append((event, dict(args))))
            self.damage.deal_damage(dict(type=3, base=10, can_trigger_atk=True),
                self.attacker, self.spell, [self.victim], sub_type=subtype)
            self.assertEqual([event for event, _ in seen], expected)
            self.assertIs(seen[0][1]['ori_event_spell'], self.spell)

    def test_qwer_nonattack_publishes_spell_effect_instead(self):
        seen = []
        self.sub(11, 'ON_SPL_EFFECT_DAMAGE', lambda args: seen.append(dict(args)))
        self.hit()
        self.assertEqual(len(seen), 1)
        self.assertEqual((seen[0]['event_origin_damage'], seen[0]['event_real_dmg']), (100, 100))

    def test_addition_skips_critical_attack_and_spell_effect_callbacks(self):
        seen = []
        for guid, event in ((11, 'ON_MAKE_CRIT'), (12, 'ON_TAKE_CRIT'),
                            (11, 'ON_ATK_DAMAGE'), (12, 'ON_TAKE_ATK_DAMAGE'),
                            (11, 'ON_SPL_EFFECT_DAMAGE')):
            self.sub(guid, event, lambda args: seen.append(args))
        self.damage.deal_damage(dict(type=3, base=10, can_trigger_atk=True),
            self.attacker, self.spell, [self.victim], sub_type=5, force_crit=True)
        self.assertEqual(seen, [])

    def test_callback_extra_info_identity_survives_critical_and_attack_stages(self):
        seen = []
        for guid, event in ((11, 'ON_MAKE_CRIT'), (12, 'ON_TAKE_CRIT'),
                            (11, 'ON_ATK_DAMAGE'), (11, 'ON_ATK_EFFECT_DAMAGE'),
                            (12, 'ON_TAKE_ATK_DAMAGE')):
            self.sub(guid, event, lambda args: seen.append(args['extra_info']))
        extra = object()
        self.damage.deal_damage(dict(type=3, base=10, can_trigger_atk=True),
            self.attacker, self.spell, [self.victim], force_crit=True, extra_info=extra)
        self.assertEqual(len(seen), 5)
        self.assertTrue(all(value is extra for value in seen))

    def test_invalid_attack_addition_refuses_before_shields_and_health(self):
        self.core.add_buff(self.victim, 1001512, self.spell, 3000)
        self.sub(12, 'ON_TAKE_ATK_DAMAGE',
                 lambda args: self.victim.extra_damage_list.append(float('nan')))
        before = self.victim.health
        with self.assertRaises(UnsupportedCombat):
            self.hit(can_trigger_atk=True)
        self.assertEqual(self.victim.health, before)
        self.assertFalse(self.combat.damage_batch)

    def test_cal_health_observes_actual_removed_health_before_wire_and_post(self):
        self.victim.health = 20
        seen = []
        self.sub(12, 'ON_CAL_HEALTH',
                 lambda args: seen.append((dict(args), self.victim.health, len(self.combat.events))))
        self.sub(12, 'ON_TAKE_DAMAGE', lambda args: seen.append('post'))
        self.hit()
        self.assertEqual(seen[0][0], dict(event_dmg_type=3, event_real_damage=100,
            event_health_reduce=100, event_real_health_reduce=20))
        self.assertEqual(seen[0][1:], (0, 0))
        self.assertEqual(seen[1], 'post')

    def test_zero_damage_skips_cal_health_but_keeps_post_damage(self):
        seen = []
        self.sub(11, 'ON_FINAL_BEFORE_MAKE_DAMAGE', lambda args: args['event_ratio_change_list'].append(0))
        self.sub(12, 'ON_CAL_HEALTH', lambda args: seen.append('health'))
        self.sub(12, 'ON_TAKE_DAMAGE', lambda args: seen.append('post'))
        self.hit()
        self.assertEqual(seen, ['post'])

    def test_numeric_producer_keeps_missing_context_guard_for_new_stages(self):
        self.sub(12, 'ON_CAL_HEALTH', lambda args: None)
        with self.assertRaises(UnsupportedCombat):
            self.damage.physical_attack(self.attacker, self.victim, 100)

    def cure(self, **proto):
        return self.damage.deal_cure(dict(type=5, base=100, **proto),
            self.attacker, self.spell, [self.victim])

    def test_before_cure_ratios_add_to_enhance_then_use_target_heal_factor(self):
        self.victim.health -= 500
        self.attacker.attributes.mods['heal_shield_enhance'] = AttrMod(org=1.5)
        self.victim.attributes.mods['heal_factor'] = AttrMod(org=.5)
        self.sub(11, 'ON_BEFORE_MAKE_CURE', lambda args: args['event_ratio_change_list'].extend([.2, .3]))
        self.assertEqual(self.cure(), (100, 100))

    def test_cure_callbacks_follow_health_and_precede_wire_with_clamped_real_cure(self):
        self.victim.health -= 20
        seen = []
        for guid, event in ((11, 'ON_BEFORE_MAKE_CURE'), (11, 'ON_MAKE_CURE'), (12, 'ON_TAKE_CURE')):
            self.sub(guid, event, lambda args, event=event: seen.append((event, dict(args), len(self.combat.events))))
        self.cure()
        self.assertEqual([row[0] for row in seen], ['ON_BEFORE_MAKE_CURE', 'ON_MAKE_CURE', 'ON_TAKE_CURE'])
        self.assertEqual(seen[1][1]['event_org_cure'], 100)
        self.assertEqual(seen[1][1]['event_real_cure'], 20)
        self.assertTrue(all(row[2] == 0 for row in seen))
        self.assertEqual(events(self.combat)[-1][0], 'NotifyUnitCure')

    def test_cure_critical_callback_precedes_multiplier_and_shared_roll(self):
        self.attacker.attributes.mods['crit'] = AttrMod(org=1)
        self.victim.health -= 500
        seen = []
        self.sub(11, 'ON_CURE_CRIT', lambda args: seen.append(dict(args)))
        self.assertEqual(self.cure(cure_can_crit=True), (200, 100))
        self.assertEqual(self.core.random.draws, 1)
        self.assertEqual((seen[0]['event_crit_ratio'], seen[0]['event_cure_before']), (2, 100))

    def test_negative_cure_ratio_retains_source_minimum_one(self):
        self.victim.health -= 20
        self.sub(11, 'ON_BEFORE_MAKE_CURE', lambda args: args['event_ratio_change_list'].append(-10))
        self.assertEqual(self.cure(), (1, 100))

    def test_invalid_cure_ratio_refuses_before_health_and_wire(self):
        self.sub(11, 'ON_BEFORE_MAKE_CURE', lambda args: args['event_ratio_change_list'].append(float('inf')))
        before = self.victim.health, len(self.combat.events)
        with self.assertRaises(UnsupportedCombat):
            self.cure()
        self.assertEqual((self.victim.health, len(self.combat.events)), before)

    def test_vampire_callback_uses_preclamp_cure_and_runs_before_wire(self):
        self.attacker.health -= 5
        self.attacker.attributes.mods['all_vamp'] = AttrMod(org=.3)
        seen = []
        self.sub(11, 'ON_VAMPIRE_CURE', lambda args: seen.append((dict(args), len(self.combat.events))))
        self.hit(is_aoe=False)
        self.assertEqual(seen[0][0], dict(event_org_cure=30, event_real_cure=5))
        self.assertEqual(seen[0][1], 0)


class OrganicCallbacks(unittest.TestCase):
    setUp = OrganicLateDamage.setUp
    hit = OrganicLateDamage.hit

    def test_actual_decoded_attack_visits_source_attack_and_health_stages(self):
        seen = []
        for guid, event in ((11, 'ON_ATK_DAMAGE'), (11, 'ON_ATK_EFFECT_DAMAGE'),
                            (16, 'ON_TAKE_ATK_DAMAGE'), (16, 'ON_CAL_HEALTH')):
            self.core.event_subscribe(guid, event, event, 0,
                lambda cb, unit, args, event=event: seen.append((event, dict(args))))
        result = self.hit()
        self.assertTrue(result['applied'])
        self.assertEqual([event for event, _ in seen], ['ON_ATK_DAMAGE', 'ON_ATK_EFFECT_DAMAGE',
            'ON_TAKE_ATK_DAMAGE', 'ON_CAL_HEALTH'])
        self.assertEqual(seen[0][1]['event_spell'].spell_id, 100101)
        self.assertEqual(seen[0][1]['event_spell'].guid, result['cast_guid'])


del FinalDamage, OrganicLateDamage

if __name__ == '__main__':
    unittest.main()
