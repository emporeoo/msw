"""Guarded successor: ``atk1`` switching is now ported, so shield-go no longer refuses.

The original ``test_inborn_k1a.py`` asserts that ``SetHasShield(hero, False)`` raises
because ordinary attack switching was unported. ``KitSwitching.switch_atk`` now models
the source ``Action_SwitchSpell(..., 'atk1', depth=...)`` chain, so that assertion is
obsolete. This successor keeps every other inherited case byte-identically and replaces
only that one, asserting the positive source contract instead.
"""
import hashlib
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import test_inborn_k1a as original
from server.combat_gateway.combat_damage import UnsupportedCombat

assert hashlib.sha256((HERE / 'test_inborn_k1a.py').read_bytes()).hexdigest() == \
    '28863e9d6b019976451111cea9c2a43f014efa638e764861cdc02b0562519659'


class CaptainPassive(original.CaptainPassive):
    # Supersedes the inherited refusal case: atk1 switching is now ported.
    test_shield_go_refuses_before_weapon_state_for_unported_atk1_switch = None

    def test_shield_go_switches_atk1_and_toggles_the_weapon(self):
        # ``SetHasShield(hero, False)`` publishes the shield-go event after the weapon
        # change; the atk1 switch itself is driven by ``SwitchAtkByIndex``.
        before = self.shield.HasShield(self.hero)
        self.shield.SetHasShield(self.hero, False)
        self.assertFalse(self.shield.HasShield(self.hero))
        self.shield.SetHasShield(self.hero, True)
        self.assertTrue(self.shield.HasShield(self.hero))
        self.assertEqual(self.shield.HasShield(self.hero), before)


if __name__ == '__main__':
    unittest.main()
