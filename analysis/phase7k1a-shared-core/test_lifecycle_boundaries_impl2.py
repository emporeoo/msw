"""Boundary probes for gated cast preflight and source initialized-cast identity."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.movement import Movement


class LifecycleBoundaries(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]

    def tearDown(self):
        self.combat.close()

    def test_native_charge_preflight_precedes_movement_stop_or_guid_allocation(self):
        movement = Movement(11, self.hero.actor_guid, self.hero.x, self.hero.z, .2, direction=.5)
        self.runtime.register_lane(movement, self.hero.faction)
        before = movement.direction, self.combat.guids.next_guid, len(self.combat.events)
        with patch.dict(kit_core.SPELLS[10000], spell_type=2, is_charge=True, charge_speed=0):
            with self.assertRaises(UnsupportedCombat):
                self.core.command(11, 'common10000', None, charge_type=1)
        self.assertEqual((movement.direction, self.combat.guids.next_guid, len(self.combat.events)), before)

    def test_native_preflight_cannot_interrupt_the_existing_recall(self):
        self.core.command(11, 'common10000', None)
        spell = self.kit.cur_spell
        self.hero.spell_lv_dict['spl2'] = 1
        before = len(self.combat.events)
        with patch.dict(kit_core.SPELLS[100121], code='common_town_portal', is_charge=True, charge_speed=0):
            with self.assertRaises(UnsupportedCombat):
                self.core.command(11, 'spl2', None, charge_type=1)
        self.assertIs(self.kit.cur_spell, spell)
        self.assertTrue(self.kit.in_channel)
        self.assertEqual(len(self.combat.events), before)

    def test_native_main_immunity_guard_precedes_guide_bar_and_status_mutation(self):
        self.core.modules['common_town_portal'] = SimpleNamespace(core=self.core, SpellStart=lambda spell: None)
        with patch.dict(kit_core.SPELLS[10000], spell_type=2, is_charge=True,
                        charge_immune_effect=0, charge_status=True, charge_time=1000):
            self.core.command(11, 'common10000', None, charge_type=1)
            spell = self.kit.cur_spell
            before = spell.status, set(self.kit.buffs), len(self.combat.events)
            self.hero.cur_force_move = object()
            with self.assertRaises(UnsupportedCombat):
                self.core.lifecycle.main(11, spell)
            self.assertEqual((spell.status, set(self.kit.buffs), len(self.combat.events)), before)

    def test_failed_source_checks_publish_distinct_initialized_cast_guids(self):
        seen = []
        self.core.event_subscribe(11, 'fail', 'ON_SPELL_CHECK_FAILED', 0,
            lambda cb, target, args: seen.append(args['event_spell']))
        self.hero.drive_move = True
        self.assertEqual(self.core.command(11, 'common10000', None), 'spell_check_failed')
        self.assertEqual(self.core.command(11, 'common10000', None), 'spell_check_failed')
        self.assertTrue(all(spell.guid > 0 for spell in seen))
        self.assertNotEqual(seen[0].guid, seen[1].guid)
        self.assertIsNone(self.kit.cur_spell)


if __name__ == '__main__':
    unittest.main()
