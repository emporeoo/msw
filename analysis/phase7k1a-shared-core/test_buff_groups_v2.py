"""Preserve grouped replacement refusal with the still-unported distance trigger."""
import hashlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_buff_groups as original
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat

assert hashlib.sha256((HERE / 'test_buff_groups.py').read_bytes()).hexdigest() == \
    '15814dcfb88185dccc5aec3dd425f8e16201b160e011a77d083ba75c0f23cc50'


class BuffGroups(original.BuffGroups):
    def test_unsupported_new_attribute_refuses_before_old_buff_is_removed(self):
        old = self.core.add_buff(self.hero, 100161, None, 1000)
        before = self.combat.guids.next_guid, len(self.combat.events), list(self.core.timers)
        with patch.dict(kit_core.BUFFS[100162], attr=[dict(id=1040, value=.2)]):
            with self.assertRaises(UnsupportedCombat):
                self.core.add_buff(self.hero, 100162, None, 2000)
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events), self.core.timers), before)
        self.assertIs(self.kit.buffs[100161], old)
        self.assertFalse(old.is_released)


if __name__ == '__main__':
    unittest.main()
