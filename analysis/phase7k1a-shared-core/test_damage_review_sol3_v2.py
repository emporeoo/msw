"""Guarded successor of ``test_sol1_damage_review.py`` for post-damage observers.

Source ``damage_system._OnDamage`` publishes ``ON_MAKE_DAMAGE``/``ON_TAKE_DAMAGE`` (and
their ADDITION pair) at the end of ``DoModifyHealth``, after the health reduction. Those
four events are therefore post-resolution observers and are no longer refused; the
pre/during-calculation events stay fail-closed exactly as before.

Only two of the ten original cases are replaced. The other eight are inherited verbatim
by loading the original module under a private name (so test discovery does not register
it twice); the original file also remains byte-identical on disk.

The original fixture makes hero 11 (the only kit hero) the *victim* and hero 16 the
attacker, so victim-side events are the ones with a subscriber surface here.
"""
import importlib.util
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match  # noqa: F401  (fixtures used by the inherited cases)
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat

_spec = importlib.util.spec_from_file_location('_sol1_damage_review_original',
                                               HERE / 'test_sol1_damage_review.py')
_original = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_original)


class DamageReview(_original.DamageReview):
    """Original suite with the two obsolete subscriber cases replaced."""

    def test_unrecognised_take_damage_subscriber_refuses_before_mutation(self):
        """Now a post-resolution observer: it runs after the hit, changing nothing."""
        seen = []
        self.core.subscribe(self.core.heroes[11], 'ON_TAKE_DAMAGE', 123,
                            lambda **kw: seen.append(kw))
        before = self.victim.health
        self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell, [self.victim])
        lost = before - self.victim.health
        self.assertGreater(lost, 0)
        self.assertEqual(len(seen), 1)
        args = seen[0]
        self.assertIs(args['event_caster'], self.attacker)
        self.assertIs(args['event_target'], self.victim)
        self.assertEqual(args['event_dmg_type'], 3)
        self.assertEqual(args['event_sub_type'], 0)
        self.assertEqual(args['event_real_damage'], lost)
        self.assertIn('event_origin_damage', args)

    def test_replaced_recall_callback_is_not_a_recognised_subscriber(self):
        """The recall handler still owns the channel; an extra observer is harmless."""
        self.victim.x = self.victim.z = -100
        self.core.command(11, 'common10000', None)
        kit = self.core.heroes[11]
        self.assertTrue(kit.in_channel)
        observers = []
        self.core.subscribe(kit, 'ON_TAKE_DAMAGE', 'probe', lambda **_: observers.append(1))
        self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell, [self.victim])
        self.assertFalse(kit.in_channel)
        self.assertEqual(observers, [1])

    def test_addition_rows_publish_only_the_addition_pair(self):
        plain, addition = [], []
        self.core.subscribe(self.core.heroes[11], 'ON_TAKE_DAMAGE', 'p',
                            lambda **kw: plain.append(kw))
        self.core.subscribe(self.core.heroes[11], 'ON_TAKE_ADDITION_DAMAGE', 'p',
                            lambda **kw: addition.append(kw))
        self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell,
                                [self.victim], sub_type=5)
        self.assertFalse(plain)
        self.assertEqual(len(addition), 1)
        self.assertEqual(addition[0]['event_sub_type'], 5)

    def test_origin_damage_is_pre_crit_and_real_damage_is_post_mitigation(self):
        """Source ``origin_damage`` is captured before the crit roll; ``real_damage`` after."""
        seen = []
        self.core.subscribe(self.core.heroes[11], 'ON_TAKE_DAMAGE', 'p',
                            lambda **kw: seen.append(kw))
        before = self.victim.health
        self.damage.deal_damage(dict(type=3, base=100), self.attacker, self.spell, [self.victim])
        self.assertEqual(len(seen), 1)
        args = seen[0]
        # REAL damage has no crit branch, so origin equals the resolved amount here.
        self.assertEqual(args['event_origin_damage'], 100.0)
        self.assertEqual(args['event_real_damage'], before - self.victim.health)
        self.assertFalse(args['event_is_crit'])

    def test_replacing_the_recall_handler_itself_still_refuses(self):
        """A subscriber must not be able to displace the load-bearing channel-break handler."""
        self.core.command(11, 'common10000', None)
        kit = self.core.heroes[11]
        spell = kit.cur_spell
        self.assertTrue(kit.in_channel)
        self.core.subscribe(kit, 'ON_TAKE_DAMAGE', spell.guid, lambda **_: None)
        with self.assertRaisesRegex(UnsupportedCombat, 'recall channel handler was replaced'):
            self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell, [self.victim])
        self.assertTrue(kit.in_channel)

    def test_pre_calculation_events_still_refuse_before_mutation(self):
        """Preserves the original fail-closed intent for events that remain unported."""
        for event in ('ON_CAL_HEALTH', 'ON_CALC_DAMAGE_REDUCE', 'ON_CURE_CRIT',
                      'ON_BEFORE_TAKE_DAMAGE', 'ON_TAKE_CRIT', 'ON_TAKE_ATK_DAMAGE'):
            with self.subTest(event=event):
                self.core.subscribe(self.core.heroes[11], event, 'test',
                                    lambda **_: self.fail('unported hook ran'))
                before = (self.victim.health, len(self.combat.events))
                with self.assertRaises(UnsupportedCombat):
                    self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell,
                                            [self.victim])
                self.assertEqual((self.victim.health, len(self.combat.events)), before)
                self.core.unsubscribe(self.core.heroes[11], event, 'test')


if __name__ == '__main__':
    unittest.main()
