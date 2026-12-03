"""Retain incoming cases; supersede only newly ported pre-defense refusals."""
import hashlib
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_core_corrections_v2 as original
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack, at
from test_kit_core_v2 import match

assert hashlib.sha256((HERE / 'test_core_corrections_v2.py').read_bytes()).hexdigest() == 'e002dbf03eab294416cd7eb735cc03bf52145c2bb2e5308f4b1ad9874f0b1fa3'
SPL2 = kit_core.SPELLS[100121]


class CoreCorrections(original.CoreCorrections):
    def test_damage_callbacks_refused_before_health_or_events_change(self):
        combat, _ = match()
        try:
            core = combat.kits
            caster, victim = combat.heroes[11], combat.heroes[16]
            spell = kit_core.Spell(100121, 'spl2', combat.guids.allocate())
            damage = kit_damage.KitDamage(core)
            # ON_MAKE_DAMAGE is now a post-resolution observer (see
            # test_damage_review_sol3_v2.py); the pre-calculation events stay fail-closed.
            for event in ('ON_CAL_HEALTH', 'ON_CALC_DAMAGE_REDUCE', 'ON_CURE_CRIT',
                          'ON_TAKE_CRIT'):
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
