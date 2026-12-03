"""Source health and fatal vetoes suppress downstream bookkeeping and death."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_final_damage_impl2 import FinalDamage
from server.combat_gateway.combat_damage import UnsupportedCombat
import health_callbacks_source_impl2 as evidence


class HealthCallbacks(unittest.TestCase):
    setUp = FinalDamage.setUp
    sub = FinalDamage.sub
    hit = FinalDamage.hit

    def test_source_regenerates(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_ratios_reduce_health_without_rewriting_real_damage(self):
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: args['event_reduce_calc_lst'].extend([.5, .5]))
        seen = []
        self.sub(12, 'ON_TAKE_DAMAGE', lambda args: seen.append(dict(args)))
        before = self.victim.health
        self.assertEqual(self.hit(), (100, 100))
        self.assertEqual(before - self.victim.health, 25)
        self.assertEqual((seen[0]['event_real_damage'], seen[0]['event_health_reduce']), (100, 25))

    def test_floor_is_applied_before_ratio_callback(self):
        self.victim.immune_health_pct = .5
        self.victim.health = self.victim.max_health * .5 + 20
        seen = []
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: seen.append(args['event_health_reduce']))
        self.hit()
        self.assertEqual(seen, [20])

    def test_nonpositive_ratio_suppresses_observers_statistics_vision_and_death(self):
        self.combat.tick = 200
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: args['event_reduce_calc_lst'].append(0))
        seen = []
        self.sub(12, 'ON_TAKE_DAMAGE', lambda args: seen.append(args))
        before = self.victim.health, self.attacker.damage_made, self.attacker.last_make_damage_tick
        mark = len(self.combat.events)
        self.hit()
        self.assertEqual((self.victim.health, self.attacker.damage_made, self.attacker.last_make_damage_tick), before)
        self.assertEqual(seen, [])
        self.assertEqual(len(self.combat.events), mark)
        self.assertEqual(self.attacker.spell_detail, {})
        self.assertFalse(self.combat.death_queue)

    def test_two_negative_ratios_still_veto(self):
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: args['event_reduce_calc_lst'].extend([-1, -1]))
        before = self.victim.health
        self.hit()
        self.assertEqual(self.victim.health, before)

    def test_fatal_callback_sees_scaled_death_damage_and_false_proxy_vetoes(self):
        self.victim.health = 20
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: args['event_reduce_calc_lst'].append(.5))
        seen = []
        def proxy(args):
            seen.append(dict(args))
            args['is_proxy_list'].append(False)
        self.sub(12, 'ON_BEFORE_TAKE_FATAL_DAMAGE', proxy)
        self.hit()
        self.assertEqual(self.victim.health, 20)
        self.assertFalse(self.combat.death_queue)
        self.assertEqual(seen[0]['death_damage'], 50)
        self.assertIs(seen[0]['event_spell'], self.spell)
        self.assertIs(seen[0]['event_attacker'], self.attacker)

    def test_nonlethal_damage_does_not_publish_fatal_callback(self):
        seen = []
        self.sub(12, 'ON_BEFORE_TAKE_FATAL_DAMAGE', lambda args: seen.append(args))
        self.hit()
        self.assertEqual(seen, [])

    def test_empty_fatal_proxy_allows_death_queue(self):
        self.victim.health = 20
        self.sub(12, 'ON_BEFORE_TAKE_FATAL_DAMAGE', lambda args: None)
        self.hit()
        self.assertEqual(self.victim.health, 0)
        self.assertEqual(len(self.combat.death_queue), 1)

    def test_invalid_ratio_refuses_before_health(self):
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: args['event_reduce_calc_lst'].append(float('nan')))
        before = self.victim.health
        with self.assertRaises(UnsupportedCombat):
            self.hit()
        self.assertEqual(self.victim.health, before)

    def test_amplified_damage_rechecks_the_existing_fatal_state_gate(self):
        self.victim.fake_dead = True
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: args['event_reduce_calc_lst'].append(1000))
        before = self.victim.health
        with self.assertRaises(UnsupportedCombat):
            self.hit()
        self.assertEqual(self.victim.health, before)

    def test_missing_source_context_refuses_health_subscriptions(self):
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: None)
        context = self.damage._context(self.attacker, self.spell)
        before = self.victim.health
        with self.assertRaises(UnsupportedCombat):
            self.combat._apply_health(context, self.victim, 100, 3, True, True)
        self.assertEqual(self.victim.health, before)


del FinalDamage

if __name__ == '__main__':
    unittest.main()
