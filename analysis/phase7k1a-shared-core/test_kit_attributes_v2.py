"""Unaccepted attribute successor v2: speed now has a source consumer, so the multi-attribute
refusal fixture uses a still-unported trigger (atk_distance). All other v1 cases are inherited.
"""
from copy import deepcopy
import hashlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_kit_attributes as original
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat

assert hashlib.sha256((HERE / 'test_kit_attributes.py').read_bytes()).hexdigest() == \
    'b5f49f32db655b89a6a0a01ecbbe834380fc2e4f5f9d9bc2c5966a425e71d58f'


class ModifierArithmetic(original.ModifierArithmetic):
    pass


class AttributeConsumers(original.AttributeConsumers):
    def test_multi_attribute_refusal_is_before_first_change(self):
        proto = deepcopy(kit_core.BUFFS[100161])
        proto['attr'] += [dict(id=1040, value=0.1)]  # atk_distance pct: trigger still unported
        with patch.dict(kit_core.BUFFS, {100161: proto}):
            before = deepcopy(self.hero.attributes.mods), self.combat.guids.next_guid, len(self.combat.events)
            with self.assertRaises(UnsupportedCombat):
                self.core.add_buff(self.hero, 100161, None, 1000)
            self.assertEqual((self.hero.attributes.mods, self.combat.guids.next_guid, len(self.combat.events)), before)
            self.assertEqual(self.core.heroes[11].buffs, {})


if __name__ == '__main__':
    unittest.main()
