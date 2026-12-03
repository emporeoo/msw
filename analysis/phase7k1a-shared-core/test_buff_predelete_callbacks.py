"""Source pre-delete callback arguments, exception handling and release cleanup."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core


class BuffPredeleteCallbacks(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]

    def tearDown(self):
        self.combat.close()

    def test_predelete_sees_live_buff_then_postdelete_sees_restored_state(self):
        with patch.dict(kit_core.BUFFS[100161], notify_client=True):
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
            mark = len(self.combat.events)
            calls = []
            def before(received, marker):
                calls.append(('before', received, marker, self.kit.buffs[100161] is buff,
                              self.hero.attributes.effective('damage_reduce'), len(self.core.timers),
                              events(self.combat, mark)))
            buff.on_before_del_callback = before
            buff.on_before_del_callbackargs = ('saved argument',)
            buff.on_del_callback = lambda: calls.append(('after', 100161 in self.kit.buffs))
            self.core.del_buff(self.hero, 100161)
            self.assertEqual(calls, [('before', buff, 'saved argument', True, .8, 1, []), ('after', False)])
            self.assertTrue(buff.is_released)
            self.assertIsNone(buff.on_before_del_callback)
            self.assertEqual(buff.on_before_del_callbackargs, ())

    def test_predelete_exception_is_logged_and_does_not_block_cleanup_or_events(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        calls = []
        def broken(received):
            self.assertIs(received, buff)
            raise RuntimeError('pre-delete callback failure')
        buff.on_before_del_callback = broken
        buff.on_del_callback = lambda: calls.append('after')
        self.core.subscribe(self.kit, 'ON_DELETED_BUFF', 'event', lambda **args: calls.append('event'))
        with self.assertLogs('server.combat_gateway.kit_core', level='ERROR') as logs:
            self.core.del_buff(self.hero, 100161)
        self.assertIn('pre-delete callback failure', '\n'.join(logs.output))
        self.assertEqual(calls, ['after', 'event'])
        self.assertTrue(buff.is_released)
        self.assertFalse(self.kit.buffs)
        self.assertFalse(self.core.timers)
        self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_predelete_can_install_postdelete_callback_and_subscriber(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        calls = []
        def before(received):
            received.on_del_callback = lambda value: calls.append(('local', value))
            received.on_del_callbackargs = (received.buff_id,)
            self.core.subscribe(self.kit, 'ON_DELETED_BUFF', 'event',
                                lambda event_buff_id, event_buff: calls.append(('event', event_buff_id)))
        buff.on_before_del_callback = before
        self.core.del_buff(self.hero, 100161)
        self.assertEqual(calls, [('local', 100161), ('event', 100161)])

    def test_stale_guid_does_not_invoke_current_buffs_predelete_callback(self):
        old = self.core.add_buff(self.hero, 100161, None, 1000)
        self.core.del_buff(self.hero, 100161)
        current = self.core.add_buff(self.hero, 100161, None, 1000)
        current.on_before_del_callback = lambda received: self.fail('stale deletion')
        self.core.del_buff(self.hero, 100161, old.guid)
        self.assertIs(self.kit.buffs[100161], current)
        self.assertFalse(current.is_released)

    def test_expiry_and_death_use_predelete_before_postdelete(self):
        for cause in ('expiry', 'death'):
            with self.subTest(cause=cause):
                self.combat.tick = 0
                buff = self.core.add_buff(self.hero, 100161, None, 1000)
                calls = []
                buff.on_before_del_callback = lambda received: calls.append(('before', received.guid))
                buff.on_del_callback = lambda: calls.append(('after', buff.guid))
                if cause == 'expiry':
                    self.combat.tick = 1000
                    self.core.advance(1000)
                else:
                    self.core.died(self.hero.guid)
                self.assertEqual(calls, [('before', buff.guid), ('after', buff.guid)])


if __name__ == '__main__':
    unittest.main()
