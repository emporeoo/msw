"""Source SpellEnd and BreakChannel callback arguments and completed-state ordering."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
from server.combat_gateway import kit_core


class SpellEndCallbacks(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.core.command(11, 'common10000', None)
        self.spell = self.kit.cur_spell

    def tearDown(self):
        self.combat.close()

    def test_end_event_uses_event_spell_and_observes_completed_cleanup(self):
        calls = []
        self.core.subscribe(self.kit, 'ON_SPELL_END', 'end',
                            lambda event_spell, break_type: calls.append(
                                (event_spell, break_type, self.kit.cur_spell, self.kit.in_channel,
                                 list(self.kit.buffs), event_spell.status)))
        self.core.end(11, kit_core.BREAK['MOVE'])
        self.assertEqual(calls, [(self.spell, kit_core.BREAK['MOVE'], None, False, [], 0)])

    def test_channel_break_follows_spell_end_with_event_spell(self):
        calls = []
        self.core.subscribe(self.kit, 'ON_SPELL_END', 'end',
                            lambda event_spell, break_type: calls.append(('end', event_spell, break_type)))
        self.core.subscribe(self.kit, 'ON_CHANNEL_BREAK', 'channel',
                            lambda event_spell: calls.append(('channel', event_spell, self.kit.cur_spell)))
        self.assertTrue(self.core.break_channel(11, kit_core.BREAK['MOVE']))
        self.assertEqual(calls, [('end', self.spell, kit_core.BREAK['MOVE']), ('channel', self.spell, None)])

    def test_dead_recall_does_not_publish_channel_break(self):
        calls = []
        self.core.subscribe(self.kit, 'ON_SPELL_END', 'end',
                            lambda event_spell, break_type: calls.append((event_spell, break_type)))
        self.core.subscribe(self.kit, 'ON_CHANNEL_BREAK', 'channel', lambda **args: self.fail('dead channel break'))
        self.hero.is_dead = True
        self.core.died(11)
        self.assertEqual(calls, [(self.spell, kit_core.BREAK['DEATH'])])

    def test_end_callback_can_start_new_cast_without_old_cleanup_destroying_it(self):
        next_spells = []
        def restart(event_spell, break_type):
            self.core.unsubscribe(self.kit, 'ON_SPELL_END', 'end')
            self.assertIs(event_spell, self.spell)
            self.assertEqual(self.core.command(11, 'common10000', None), 'started')
            next_spells.append(self.kit.cur_spell)
        self.core.subscribe(self.kit, 'ON_SPELL_END', 'end', restart)
        self.core.end(11)
        self.assertIs(self.kit.cur_spell, next_spells[0])
        self.assertIsNot(self.kit.cur_spell, self.spell)
        self.assertTrue(self.kit.in_channel)
        self.assertIn(kit_core.GOHOME, self.kit.buffs)

    def test_throwing_end_callback_leaves_completed_state_and_skips_channel_event(self):
        def broken(event_spell, break_type):
            raise RuntimeError('end callback failure')
        self.core.subscribe(self.kit, 'ON_SPELL_END', 'end', broken)
        self.core.subscribe(self.kit, 'ON_CHANNEL_BREAK', 'channel', lambda **args: self.fail('later channel event'))
        with self.assertRaisesRegex(RuntimeError, 'end callback failure'):
            self.core.break_channel(11, kit_core.BREAK['MOVE'])
        self.assertIsNone(self.kit.cur_spell)
        self.assertFalse(self.kit.in_channel)
        self.assertFalse(self.kit.buffs)
        self.assertEqual(self.spell.status, 0)


if __name__ == '__main__':
    unittest.main()
