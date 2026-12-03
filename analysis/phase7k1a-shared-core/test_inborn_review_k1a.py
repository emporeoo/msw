"""Reviewer findings A1/A2 on the inborn batch: refusals must precede state changes."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_inborn_k1a import InbornBase
from server.combat_gateway import kit_inborn
from server.combat_gateway.combat_damage import UnsupportedCombat


class ReviewCorrections(InbornBase):
    def test_a1_shield_back_refusal_precedes_weapon_state_and_notify(self):
        self.assertTrue(self.inborn.fast_cast(self.inborn.learned_spell(11, 100151)))
        self.hero.time_rate = .5
        before = self.state(), self.inborn.shield.HasShield(self.hero), dict(self.inborn.shield.weapon_status)
        with self.assertRaisesRegex(UnsupportedCombat, 'neutral unit clock'):
            self.inborn.shield.SetHasShield(self.hero, True)
        self.assertEqual((self.state(), self.inborn.shield.HasShield(self.hero),
                          dict(self.inborn.shield.weapon_status)), before)

    def test_a1_unpinned_level_shield_refuses_first(self):
        self.assertTrue(self.inborn.fast_cast(self.inborn.learned_spell(11, 100151)))
        rows = [[1, 18, 9]]
        before = self.state()
        with patch.dict(kit_inborn.PASSIVE, INDEX_SHIELD_BUFF_DICT=rows), self.assertRaisesRegex(UnsupportedCombat, 'outside'):
            self.inborn.shield.SetHasShield(self.hero, True)
        self.assertEqual(self.state(), before)

    def test_a2_tile_dependent_forbid_refuses_before_any_inborn_start(self):
        rows = dict(kit_inborn.DATA['heroes']['1001'], inborn=[100151, 10013])
        rows['learned'] = [row for row in rows['learned'] if row[0] != 10018]
        self.kit.forbids['10013'] = {5}
        before = self.state()
        with patch.dict(kit_inborn.DATA['heroes'], {'1001': rows}):
            with self.assertRaisesRegex(UnsupportedCombat, 'parent-tile'):
                self.inborn.cast_inborn(11)
        self.assertEqual(self.state(), before)


if __name__ == '__main__':
    unittest.main()
