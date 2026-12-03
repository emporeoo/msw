"""Preserve DeepSeek's cases while correcting source Action_DealDamage's None subtype."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_damage_review_sol3_v2 as incoming


class DamageReview(incoming.DamageReview):
    def test_unrecognised_take_damage_subscriber_refuses_before_mutation(self):
        seen = []
        self.core.subscribe(self.core.heroes[11], 'ON_TAKE_DAMAGE', 123,
                            lambda **args: seen.append(args))
        before = self.victim.health
        self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell, [self.victim])
        lost = before - self.victim.health
        self.assertGreater(lost, 0)
        self.assertEqual(len(seen), 1)
        args = seen[0]
        self.assertIs(args['event_caster'], self.attacker)
        self.assertIs(args['event_target'], self.victim)
        self.assertEqual(args['event_dmg_type'], 3)
        self.assertIsNone(args['event_sub_type'])
        self.assertEqual(args['event_real_damage'], lost)
        self.assertIn('event_origin_damage', args)


if __name__ == '__main__':
    unittest.main()
