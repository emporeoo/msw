"""Deep-state regressions for the separate speed review's retained-buff finding."""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_speed_repair as fixture
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class SpeedRefusal(unittest.TestCase):
    setUp = fixture.SpeedPath.setUp

    def test_old_speed_removal_refusal_preserves_old_buff_deep_state(self):
        with patch.dict(kit_core.BUFFS[100161], group_id=9000, attr=[dict(id=1012, value=.2)]), \
                patch.dict(kit_core.BUFFS[100162], group_id=9000):
            old = self.core.add_buff(self.hero, 100161, None, 1000)
            self.combat.runtime.lanes[11].fountain = SimpleNamespace()
            before = deepcopy(old.__dict__)
            with self.assertRaisesRegex(UnsupportedCombat, 'unported fountain speed owner'):
                self.core.add_buff(self.hero, 100162, None, 2000, ignore_control_reduce=True)
            self.assertEqual(old.__dict__, before)
            self.assertIs(self.core.heroes[11].buffs[100161], old)

    def test_group_replacement_refusal_preserves_old_buff_deep_state(self):
        with patch.dict(kit_core.BUFFS[100161], group_id=9000), \
                patch.dict(kit_core.BUFFS[100162], group_id=9000, attr=[dict(id=1012, value=.2)]):
            old = self.core.add_buff(self.hero, 100161, None, 1000)
            self.combat.runtime.lanes[11].fountain = SimpleNamespace()
            before = deepcopy(old.__dict__)
            with self.assertRaisesRegex(UnsupportedCombat, 'unported fountain speed owner'):
                self.core.add_buff(self.hero, 100162, None, 2000, ignore_control_reduce=True)
            self.assertEqual(old.__dict__, before)
            self.assertIs(self.core.heroes[11].buffs[100161], old)

    def test_same_speed_buff_refresh_refusal_preserves_old_buff_deep_state(self):
        old = self.core.add_buff(self.hero, 1001111, self.spell, 0)
        self.combat.runtime.lanes[11].fountain = SimpleNamespace()
        before = deepcopy(old.__dict__)
        with self.assertRaisesRegex(UnsupportedCombat, 'unported fountain speed owner'):
            self.core.add_buff(self.hero, 1001111, self.spell, 0, ignore_control_reduce=True)
        self.assertEqual(old.__dict__, before)

    def test_source_preadd_callbacks_keep_their_side_effects_on_consumer_refusal(self):
        with patch.dict(kit_core.BUFFS[100161], group_id=9000), \
                patch.dict(kit_core.BUFFS[100162], group_id=9000, attr=[dict(id=1012, value=.2)]):
            old = self.core.add_buff(self.hero, 100161, None, 1000)
            self.combat.runtime.lanes[11].fountain = SimpleNamespace()
            seen = []
            for event in ('ON_BEFORE_BUFF', 'ON_BEFORE_ADDED_BUFF'):
                self.core.event_subscribe(11, event, event, 0,
                    lambda cb, unit, args, event=event: seen.append(event))
            with self.assertRaises(UnsupportedCombat):
                self.core.add_buff(self.hero, 100162, None, 2000, ignore_control_reduce=True)
            self.assertEqual(seen, ['ON_BEFORE_BUFF', 'ON_BEFORE_ADDED_BUFF'])
            self.assertFalse(old.ignore_control_reduce)


if __name__ == '__main__':
    unittest.main()
