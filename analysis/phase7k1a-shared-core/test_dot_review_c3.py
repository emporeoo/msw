"""Independent DOT review R3/R4: source pre/post-debuff event boundaries."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_dot_callbacks_c3 import DotCallbacks


class DotReview(unittest.TestCase):
    setUp = DotCallbacks.setUp
    sub = DotCallbacks.sub
    add = DotCallbacks.add

    def test_dead_timed_target_publishes_before_debuff_before_rejection(self):
        self.victim.is_dead = True
        seen = []
        self.sub(12, 'ON_BEFORE_DEBUFF', lambda args: seen.append(args['event_buff_id']))
        before = self.combat.guids.next_guid, len(self.combat.events)
        self.assertIsNone(self.add())
        self.assertEqual(seen, [1021131])
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events)), before)
        self.assertFalse(self.core.coroutines.tasks)

    def test_before_debuff_can_change_dead_state_before_source_eligibility_check(self):
        self.victim.is_dead = True
        self.sub(12, 'ON_BEFORE_DEBUFF', lambda args: setattr(self.victim, 'is_dead', False))
        self.assertIsNotNone(self.add())
        self.assertFalse(self.victim.is_dead)

    def test_target_post_debuff_deletion_keeps_caster_event_but_skips_final_added(self):
        seen = []
        def removed(args):
            seen.append('target')
            self.core.del_buff(self.victim, args['event_buff_id'])
        self.sub(12, 'ON_ADDED_DEBUFF', removed)
        self.sub(11, 'ON_ADD_DEBUFF', lambda args: seen.append('caster'))
        self.sub(12, 'ON_ADDED_BUFF', lambda args: seen.append('final'))
        self.assertIsNone(self.add())
        self.assertEqual(seen, ['target', 'caster'])
        self.assertFalse(self.core.heroes[12].buffs)

    def test_caster_post_debuff_deletion_skips_final_added(self):
        seen = []
        self.sub(12, 'ON_ADDED_DEBUFF', lambda args: seen.append('target'))
        def removed(args):
            seen.append('caster')
            self.core.del_buff(args['event_target'], args['event_buff_id'])
        self.sub(11, 'ON_ADD_DEBUFF', removed)
        self.sub(12, 'ON_ADDED_BUFF', lambda args: seen.append('final'))
        self.assertIsNone(self.add())
        self.assertEqual(seen, ['target', 'caster'])


del DotCallbacks

if __name__ == '__main__':
    unittest.main()
