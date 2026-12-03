"""Guarded unaccepted successor: supported callback stages have positive C3 cases."""
import hashlib
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_damage_limits_cure as original
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack, at
from test_kit_core_v2 import match

assert hashlib.sha256((HERE / 'test_damage_limits_cure.py').read_bytes()).hexdigest() == '9e02fe6048ffb326b7e767ad65a56542662651c9a8d93af2c9ca4564ba73123b'
SPL2 = kit_core.SPELLS[100121]


class DamageLimitsCure(original.DamageLimitsCure):
    def test_cure_hook_refusal_before_shared_roll_and_empty_target_no_draw(self):
        proto = dict(type=5, base=50, cure_can_crit=True)
        self.assertEqual(self.damage.deal_cure(proto, self.caster, self.spell, []), (0, 0))
        self.core.subscribe(self.core.heroes[11], 'ON_DAMAGE_DODGE', 'x', lambda **_: None)
        before = self.caster.health, len(self.combat.events)
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_cure(proto, self.caster, self.spell, [self.caster])
        self.assertEqual(self.core.random.draws, 0)
        self.assertEqual((self.caster.health, len(self.combat.events)), before)


if __name__ == '__main__':
    unittest.main()
