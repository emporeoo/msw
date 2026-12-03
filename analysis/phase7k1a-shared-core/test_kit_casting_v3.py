"""Unaccepted casting successor v3: cannot_forbid is resolved without a tile read when unobservable.

Every v2 case is inherited unchanged except the parent-tile refusal. The source getter is a pure
read, so the exemption is only refused when the non-root branch would return a different result.
"""
import hashlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_kit_casting_v2 as original
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat

assert hashlib.sha256((HERE / 'test_kit_casting_v2.py').read_bytes()).hexdigest() == \
    '6cb6ec00402d650c0f2a4ea8d8b05f2106d9468c02db3522e5a367404c870759'


class KitCasting(original.KitCasting):
    def test_parent_tile_exemption_and_scaled_timers_stay_gated(self):
        with patch.dict(kit_core.SPELLS[10000], cannot_forbid=True):
            self.assertFalse(self.casting.is_forbidden(11, self.spell))
            self.casting.set_forbid(11, 'common10000')
            with self.assertRaises(UnsupportedCombat):
                self.casting.is_forbidden(11, self.spell)
            self.casting.set_forbid(11, None)
            self.assertTrue(self.casting.is_forbidden(11, self.spell))
            self.casting.cancel_forbid(11, None)
            self.casting.cancel_forbid(11, 'common10000')
        self.hero.time_rate = .5
        before = self.combat.guids.next_guid, len(self.combat.events), list(self.core.timers)
        with self.assertRaises(UnsupportedCombat):
            self.casting.set_forbid(11, 10000, duration=1000)
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events), self.core.timers), before)


if __name__ == '__main__':
    unittest.main()
