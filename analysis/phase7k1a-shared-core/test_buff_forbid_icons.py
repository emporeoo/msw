"""Buff-owned forbid tokens share the existing source slot-index services."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class BuffForbidIcons(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]

    def tearDown(self):
        self.combat.close()

    def test_buff_sets_forbid_before_add_notification_and_cancels_after_delete_notification(self):
        with patch.dict(kit_core.BUFFS[100161], forbid_icon=[0, 1], notify_client=True):
            mark = len(self.combat.events)
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
            self.assertEqual(self.kit.forbids, {'atk1': {buff.guid}, 'spl1': {buff.guid}})
            self.assertEqual([name for name, _ in events(self.combat, mark)],
                             ['NotifySpellForbid', 'NotifySpellForbid', 'NotifyAddBuff'])
            mark = len(self.combat.events)
            self.core.del_buff(self.hero, 100161)
            self.assertEqual([name for name, _ in events(self.combat, mark)],
                             ['NotifyDelBuff', 'NotifyCancelSpellForbid', 'NotifyCancelSpellForbid'])
            self.assertFalse(self.kit.forbids)

    def test_refresh_keeps_original_token_without_duplicate_forbid(self):
        with patch.dict(kit_core.BUFFS[100161], forbid_icon=[1]):
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
            mark = len(self.combat.events)
            self.assertIs(self.core.add_buff(self.hero, 100161, None, 2000), buff)
            self.assertEqual(self.kit.forbids, {'spl1': {buff.guid}})
            self.assertNotIn('NotifySpellForbid', [name for name, _ in events(self.combat, mark)])

    def test_same_slot_from_two_buffs_keeps_other_token_when_one_is_removed(self):
        with patch.dict(kit_core.BUFFS[100161], forbid_icon=[1]), \
                patch.dict(kit_core.BUFFS[kit_core.GOHOME], forbid_icon=[1]):
            one = self.core.add_buff(self.hero, 100161, None, 1000)
            two = self.core.add_buff(self.hero, kit_core.GOHOME, None, 2000)
            self.assertEqual(self.kit.forbids['spl1'], {one.guid, two.guid})
            self.core.del_buff(self.hero, 100161)
            self.assertEqual(self.kit.forbids['spl1'], {two.guid})
            self.core.del_buff(self.hero, kit_core.GOHOME)
            self.assertNotIn('spl1', self.kit.forbids)

    def test_postdelete_callback_sees_cleared_tokens_and_can_readd_same_id(self):
        with patch.dict(kit_core.BUFFS[100161], forbid_icon=[1]):
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
            calls = []
            def after():
                calls.append(dict(self.kit.forbids))
                self.core.add_buff(self.hero, 100161, None, 1000)
            buff.on_del_callback = after
            self.core.del_buff(self.hero, 100161)
            self.assertEqual(calls, [{}])
            replacement = self.kit.buffs[100161]
            self.assertEqual(self.kit.forbids['spl1'], {replacement.guid})

    def test_unsupported_index_in_later_position_refuses_before_any_mutation(self):
        with patch.dict(kit_core.BUFFS[100161], forbid_icon=[0, 5]):
            before = self.combat.guids.next_guid, len(self.combat.events), self.hero.attributes.effective('damage_reduce')
            with self.assertRaises(UnsupportedCombat):
                self.core.add_buff(self.hero, 100161, None, 1000)
            self.assertEqual((self.combat.guids.next_guid, len(self.combat.events),
                              self.hero.attributes.effective('damage_reduce')), before)
            self.assertFalse(self.kit.forbids)
            self.assertFalse(self.kit.buffs)

    def test_expiry_and_death_clear_tokens(self):
        with patch.dict(kit_core.BUFFS[100161], forbid_icon=[0]):
            self.core.add_buff(self.hero, 100161, None, 1000)
            self.combat.tick = 1000
            self.core.advance(1000)
            self.assertFalse(self.kit.forbids)
            self.core.add_buff(self.hero, 100161, None, 1000)
            self.core.died(self.hero.guid)
            self.assertFalse(self.kit.forbids)

    def test_common_index_blocks_recall_until_buff_is_deleted(self):
        with patch.dict(kit_core.BUFFS[100161], forbid_icon=[7]):
            self.core.add_buff(self.hero, 100161, None, 1000)
            self.assertEqual(self.core.command(self.hero.guid, 'common10000', None), 'forbidden')
            self.core.del_buff(self.hero, 100161)
            self.assertEqual(self.core.command(self.hero.guid, 'common10000', None), 'started')


if __name__ == '__main__':
    unittest.main()
