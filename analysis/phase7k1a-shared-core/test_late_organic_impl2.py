"""Late source stages through decoded100101 primary and NORMAL_RANGE calls."""
from pathlib import Path
import sys
import unittest
import json

sys.path.insert(0, str(Path(__file__).resolve().parent))
from server.combat_gateway.tests.test_phase7h2_hero_combat import organic, send_attack, at
import late_organic_source_impl2 as evidence


class OrganicLateDamage(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime, self.hero, self.target, self.movement = organic(humans={16, 17, 18})
        self.addCleanup(self.combat.close)
        self.combat.enable_kits()
        self.core = self.combat.kits

    def sub(self, callback):
        self.core.event_subscribe(11, 'late', 'ON_FINAL_BEFORE_MAKE_DAMAGE', 0,
                                  lambda cb, unit, args: callback(args))

    def hit(self):
        send_attack(self.combat, self.movement, self.target)
        at(self.runtime, 400)
        return next(row for row in self.combat.attacks.results if row['event'] == 'hit')

    def test_source_producer_scopes_regenerate(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_actual_attack_publishes_real_guid_and_ratio_reaches_health(self):
        seen = []
        def final(args):
            seen.append(args['event_spell'])
            args['event_ratio_change_list'].append(.5)
        self.sub(final)
        before = self.target.health
        result = self.hit()
        self.assertTrue(result['applied'])
        self.assertEqual(before - self.target.health, 43)
        self.assertEqual((seen[0].spell_id, seen[0].caster_guid), (100101, 11))
        self.assertGreater(seen[0].guid, 0)

    def test_primary_and_secondary_action_calls_have_separate_first_flags(self):
        for guid, x, z in ((17, 15, 2), (18, 18, 3)):
            unit = self.combat.heroes[guid]
            unit.x, unit.z = self.hero.x + x, self.hero.z + z
            unit.pos_snapshot.clear()
            unit.pos_snapshot.append((unit.x, unit.z))
        seen = []
        self.sub(lambda args: seen.append((args['event_target'].guid,
                                          args['event_is_first'], args['event_sub_type'])))
        self.hit()
        self.assertEqual(seen, [(16, True, None), (17, True, 7), (18, False, 7)])

    def test_callback_immunity_before_modify_health_suppresses_hit(self):
        self.sub(lambda args: setattr(args['event_target'], 'invincible', True))
        before = self.target.health
        result = self.hit()
        self.assertEqual(self.target.health, before)
        self.assertFalse(result['applied'])

    def health_veto(self):
        self.core.event_subscribe(16, 'health', 'ON_BEFORE_CAL_HEALTH', 0,
            lambda cb, unit, args: args['event_reduce_calc_lst'].append(0))

    def test_health_veto_keeps_organic_stats_and_observers_suppressed(self):
        self.health_veto()
        seen = []
        self.core.event_subscribe(16, 'post', 'ON_TAKE_DAMAGE', 0,
                                  lambda cb, unit, args: seen.append(args))
        before = self.target.health
        result = self.hit()
        self.assertEqual(self.target.health, before)
        self.assertFalse(result['applied'])
        self.assertEqual(self.hero.damage_made, 0)
        self.assertEqual(self.hero.spell_detail, {})
        self.assertEqual(seen, [])

    def test_health_veto_preserves_source_vampire_cure_before_health_stage(self):
        self.health_veto()
        self.combat.economy.modify_health(self.hero, -500, notify=False)
        self.core.attributes.modify(self.hero, 'all_vamp', 'val', .2)
        before = self.hero.health
        self.hit()
        self.assertAlmostEqual(self.hero.health - before, 86 * .2)


if __name__ == '__main__':
    unittest.main()
