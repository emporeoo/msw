"""Guarded unaccepted successor: supported callback stages have positive C3 cases."""
import hashlib
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_core_corrections_v3 as original
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack, at
from test_kit_core_v2 import match

assert hashlib.sha256((HERE / 'test_core_corrections_v3.py').read_bytes()).hexdigest() == '99bdb5316a80d322e170dd44d18c326a807df373caaaf2067b59de895c122f8d'
SPL2 = kit_core.SPELLS[100121]


class CoreCorrections(original.CoreCorrections):
    def test_damage_callbacks_refused_before_health_or_events_change(self):
        combat, _ = match()
        try:
            core = combat.kits
            caster, victim = combat.heroes[11], combat.heroes[16]
            spell = kit_core.Spell(100121, 'spl2', combat.guids.allocate())
            damage = kit_damage.KitDamage(core)
            for event in ('ON_CALC_DAMAGE_REDUCE', 'ON_DAMAGE_DODGE'):
                core.subscribe(core.heroes[11], event, 'test', lambda **_: self.fail('unported hook ran'))
                before = victim.health, len(combat.events)
                with self.assertRaises(UnsupportedCombat):
                    damage.deal_damage(kit_core.SPELLS[100121]['damage'][0], caster, spell, [victim])
                self.assertEqual((victim.health, len(combat.events)), before)
                core.unsubscribe(core.heroes[11], event, 'test')
        finally:
            combat.close()


if __name__ == '__main__':
    unittest.main()
