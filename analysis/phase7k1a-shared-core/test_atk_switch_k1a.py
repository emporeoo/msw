"""Source ``Action_SwitchSpell(..., 'atk1', depth=...)`` ordinary-attack switching.

Pinned source: ``spell_system.SwitchSpell`` (:164) and
``spell_comp.spellSwitchSlot`` (:1012). A positive ``depth`` walks the ``switch_id``
chain that many steps forward, appending each intermediate id to the slot record; a
negative ``depth`` pops that many recorded ids and switches back. ``SwitchSpell`` also
zeroes ``atk_index``/``last_normal_attack_time`` for ``atk1`` and emits
``NotifyUISwitchSpell``. ``shield_util.SwitchAtkByIndex`` converts an absolute index into
``depth = atk_index - spellGetSwitchIndex('atk1')``.
"""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import test_kit_core_v2 as base
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.kit_core import SPELLS


class AtkSwitch(unittest.TestCase):
    def setUp(self):
        self.combat, _ = base.match()
        self.addCleanup(self.combat.close)
        self.core = self.combat.enable_kits()
        self.hero = self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.switching = self.core.switching
        # 100101 -> 100102 -> 100103 -> 100101 is the loaded ordinary-attack chain.
        self.hero.current_atk1 = 100101

    def frames(self, start, name):
        return [frame for event, frame in self.combat.events[start:] if event == name]

    def test_one_step_forward_follows_the_source_switch_chain(self):
        result = self.switching.switch_atk(11, 1)
        self.assertEqual(result.spell_id, 100102)
        self.assertEqual(self.hero.current_atk1, 100102)
        self.assertEqual(self.switching.switch_index(11, 'atk1'), 1)
        self.assertEqual(self.switching.records[(11, 'atk1')], [100101])

    def test_two_steps_forward_records_every_intermediate_id(self):
        self.switching.switch_atk(11, 2)
        self.assertEqual(self.hero.current_atk1, 100103)
        self.assertEqual(self.switching.records[(11, 'atk1')], [100101, 100102])

    def test_negative_depth_walks_back_through_the_record(self):
        self.switching.switch_atk(11, 2)
        self.switching.switch_atk(11, -1)
        self.assertEqual(self.hero.current_atk1, 100102)
        self.assertEqual(self.switching.records[(11, 'atk1')], [100101])
        self.switching.switch_atk(11, -1)
        self.assertEqual(self.hero.current_atk1, 100101)
        self.assertNotIn((11, 'atk1'), self.switching.records)

    def test_switch_emits_the_source_notification_with_slot_and_target(self):
        start = len(self.combat.events)
        self.switching.switch_atk(11, 1)
        self.assertEqual(len(self.frames(start, 'NotifyUISwitchSpell')), 1)

    def test_switch_publishes_the_source_switch_event(self):
        seen = []
        self.core.subscribe(self.core.heroes[11], 'ON_SWITCH_SPELL', 'x', lambda **kw: seen.append(kw))
        self.switching.switch_atk(11, 1)
        self.assertEqual([row['event_spell_slot'] for row in seen], ['atk1'])
        self.assertEqual([row['event_switch_spell'].spell_id for row in seen], [100102])

    def test_cancel_switch_time_comes_from_the_pinned_row(self):
        # 100102 pins cancel_switch_time 4000; the first switch in a chain reports it.
        self.switching.switch_atk(11, 1)
        self.assertEqual(self.switching._flag(100102, 'cancel_switch_time'), 4000)

    def test_zero_and_non_integer_depth_are_refused_before_mutation(self):
        for depth in (0, 1.0, '1', None):
            with self.subTest(depth=depth):
                with self.assertRaises(UnsupportedCombat):
                    self.switching.switch_atk(11, depth)
        self.assertEqual(self.hero.current_atk1, 100101)
        self.assertEqual(self.switching.records, {})

    def test_unregistered_hero_is_refused(self):
        with self.assertRaises(UnsupportedCombat):
            self.switching.switch_atk(99, 1)

    def test_switch_index_matches_the_recorded_depth(self):
        self.assertEqual(self.switching.switch_index(11, 'atk1'), 0)
        self.switching.switch_atk(11, 1)
        self.assertEqual(self.switching.switch_index(11, 'atk1'), 1)
        self.switching.switch_atk(11, 1)
        self.assertEqual(self.switching.switch_index(11, 'atk1'), 2)

    def test_switch_atk_by_index_is_a_no_op_at_the_current_index(self):
        from server.combat_gateway.kit_inborn import CaptainPassive
        shield = self.core.inborn.shield
        before = dict(self.switching.records)
        shield.SwitchAtkByIndex(self.hero, 0)
        self.assertEqual(self.switching.records, before)
        self.assertEqual(self.hero.current_atk1, 100101)

    def test_switch_atk_by_index_reaches_the_requested_index(self):
        shield = self.core.inborn.shield
        shield.SwitchAtkByIndex(self.hero, 1)
        self.assertEqual(self.hero.current_atk1, 100102)
        self.assertEqual(self.switching.switch_index(11, 'atk1'), 1)
        shield.SwitchAtkByIndex(self.hero, 0)
        self.assertEqual(self.hero.current_atk1, 100101)
        self.assertNotIn((11, 'atk1'), self.switching.records)


if __name__ == '__main__':
    unittest.main()
