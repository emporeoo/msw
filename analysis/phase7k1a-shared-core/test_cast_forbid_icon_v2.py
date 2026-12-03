"""Unaccepted successor: clock-backed break cooldowns; original cast-forbid suite preserved."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat

RECALL = 10000


class CastForbidIcon(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = match()
        self.core = self.combat.kits
        self.hero = self.combat.heroes[11]
        self.kit = self.core.heroes[11]

    def tearDown(self):
        self.combat.close()

    def cast(self, slot='common10000'):
        return self.core.command(11, slot, None)

    def test_forbid_icon_sets_and_clears_tokens_around_the_cast(self):
        with patch.dict(kit_core.SPELLS[RECALL], {'forbid_icon': [0, 3]}):
            start = len(self.combat.events)
            self.assertEqual(self.cast(), 'started')
            spell = self.kit.cur_spell
            self.assertEqual({key: sorted(value) for key, value in self.kit.forbids.items()},
                             {'atk1': [spell.guid], 'spl3': [spell.guid]})
            # The forbidden slot now refuses a new cast.
            self.assertEqual(self.core.command(11, 'common10000', None), 'busy')
            self.core.end(11)
            self.assertEqual(self.kit.forbids, {})
            names = [name for name, _ in events(self.combat, start)]
            self.assertEqual(names.count('NotifySpellForbid'), 2)
            self.assertEqual(names.count('NotifyCancelSpellForbid'), 2)

    def test_forbid_icon_index_groups_refuse_before_mutation(self):
        for indexes in ([5], [6], [8], [9], [10]):
            with patch.dict(kit_core.SPELLS[RECALL], {'forbid_icon': indexes}):
                before = (dict(self.kit.forbids), self.kit.cur_spell, self.hero.status,
                          len(self.combat.events))
                with self.assertRaises(UnsupportedCombat):
                    self.cast()
                self.assertEqual((dict(self.kit.forbids), self.kit.cur_spell, self.hero.status,
                                  len(self.combat.events)), before)

    def test_common_index_forbids_every_common_slot(self):
        with patch.dict(kit_core.SPELLS[RECALL], {'forbid_icon': [7]}):
            self.assertEqual(self.cast(), 'started')
            self.assertEqual(set(self.kit.forbids), {'common10000'})
            self.core.end(11)
            self.assertEqual(self.kit.forbids, {})

    def test_missing_animation_break_event_ends_without_cooldown_reentry(self):
        with patch.dict(kit_core.SPELLS[RECALL], {'forbid_icon': [0],
                                                 'break_event': 'break',
                                                 'break_cd': 2000}):
            self.assertEqual(self.cast(), 'started')
            spell = self.kit.cur_spell
            self.core.end(11, kit_core.BREAK['MOVE'])
            self.assertIsNone(self.kit.cur_spell)
            self.assertEqual(spell.status, 0)
            self.assertEqual(self.kit.forbids, {})
            self.assertEqual(self.kit.cooldowns[RECALL], 0)

    def test_no_break_event_ends_normally_on_break(self):
        with patch.dict(kit_core.SPELLS[RECALL], {'forbid_icon': [0]}):
            self.assertEqual(self.cast(), 'started')
            self.core.end(11, kit_core.BREAK['MOVE'])
            self.assertIsNone(self.kit.cur_spell)
            self.assertEqual(self.kit.forbids, {})

    def test_failed_start_restores_forbids_and_cooldowns(self):
        with patch.dict(kit_core.SPELLS[RECALL], {'forbid_icon': [0]}):
            self.kit.forbids['spl1'] = {7}
            before = (dict(self.kit.forbids), dict(self.kit.cooldowns), self.kit.cur_spell,
                      self.hero.status)
            self.core.subscribe(self.kit, 'ON_SPELL_ENTER_CD', 'x', lambda **_: [1 / 0][0])
            try:
                with self.assertRaises(ZeroDivisionError):
                    self.cast()
            finally:
                self.core.unsubscribe(self.kit, 'ON_SPELL_ENTER_CD', 'x')
            self.assertEqual((dict(self.kit.forbids), dict(self.kit.cooldowns), self.kit.cur_spell,
                              self.hero.status), before)


if __name__ == '__main__':
    unittest.main()
