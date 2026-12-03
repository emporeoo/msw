"""Source lifecycle mechanism fixtures, not ported charge abilities or live proof."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match, request, events
from server.combat_gateway import kit_core, kit_input
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.combat_damage import UnsupportedCombat

PRE, MAIN, CANCEL = 1, 0, 2


class CastLifecycle(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.calls = []
        self.module = SimpleNamespace(core=self.core,
            SpellStart=lambda spell: self.calls.append(('start', spell.status)),
            SpellMainCast=lambda spell: self.calls.append(('main', spell.status)),
            SpellEnd=lambda spell: self.calls.append(('end', spell.status)))
        self.core.modules['common_town_portal'] = self.module
        self.override = patch.dict(kit_core.SPELLS[10000], is_charge=True, charge_time=1000,
            charge_need_time=500, charge_status=True, charge_immune_effect=1,
            spell_type=kit_core.E['ESpellType']['QWER'], casting_immune_effect=0,
            cooldown=2000, cost_value=40, charge_cancel_cd=.25,
            rebuild_charge_cancel_cd=.75, charge_cancel_cost=.5)
        self.override.start()
        self.hero.mana = 100

    def tearDown(self):
        self.combat.close()
        self.override.stop()

    def pre(self):
        self.assertEqual(self.core.command(11, 'common10000', None, charge_type=PRE), 'started')
        return self.kit.cur_spell

    def tick(self, value):
        self.combat.tick = value
        self.core.advance(value)

    def test_pre_main_and_end_own_resources_cooldown_guide_immunity_and_callbacks(self):
        spell = self.pre()
        self.assertEqual(spell.status, kit_core.E['ESpellCastStatus']['PRE_CAST'])
        self.assertEqual(self.hero.mana, 60)
        self.assertNotIn(10000, self.kit.cooldowns)
        self.assertIn(126, self.kit.buffs)
        self.assertEqual(self.kit.immunes, {spell.guid: 1})
        self.assertEqual(self.calls, [('start', 1)])
        self.tick(400)
        self.assertEqual(self.core.command(11, 'common10000', None), 'main_cast')
        self.assertNotIn(126, self.kit.buffs)
        self.assertFalse(self.kit.immunes)
        self.assertEqual(self.kit.cooldowns[10000], 2400)
        self.assertEqual(self.calls, [('start', 1), ('main', 2)])
        self.core.end(11)
        self.assertEqual(self.calls[-1], ('end', 0))

    def test_cancel_refunds_source_ratio_and_starts_only_cancel_cooldown(self):
        self.pre()
        self.tick(200)
        result = self.core.command(11, 'common10000', None, charge_type=CANCEL)
        self.assertEqual(result, 'cancelled_charge')
        self.assertEqual(self.hero.mana, 80)
        self.assertEqual(self.kit.cooldowns[10000], 1700)
        self.assertIsNone(self.kit.cur_spell)
        self.assertFalse(self.kit.immunes)
        self.assertNotIn(126, self.kit.buffs)

    def test_restore_cd_uses_distinct_rebuild_ratio(self):
        self.pre()
        self.core.command(11, 'common10000', None, charge_type=CANCEL, restore_cd=True)
        self.assertEqual(self.kit.cooldowns[10000], 500)

    def test_charge_timeout_is_time_plus300_not_the_guide_buff_expiry(self):
        spell = self.pre()
        self.tick(1000)
        self.assertIs(self.kit.cur_spell, spell)
        self.assertNotIn(126, self.kit.buffs)
        self.tick(1299)
        self.assertIs(self.kit.cur_spell, spell)
        self.tick(1300)
        self.assertIsNone(self.kit.cur_spell)
        self.assertEqual(self.hero.mana, 80)

    def test_auto_timeout_main_cast_and_late_timer_after_release_do_not_repeat(self):
        with patch.dict(kit_core.SPELLS[10000], charge_over_time_cast=True):
            spell = self.pre()
            self.tick(1300)
            self.assertIs(self.kit.cur_spell, spell)
            self.assertEqual(spell.status, 2)
            self.assertEqual(self.calls.count(('main', 2)), 1)
        self.core.end(11)
        self.tick(2500)
        self.assertEqual(self.calls.count(('main', 2)), 1)

    def test_start_tick_zero_retains_source_final_charged_time_quirk(self):
        spell = self.pre()
        self.tick(500)
        self.core.command(11, 'common10000', None)
        self.assertEqual(spell.final_charged_time, 0)

    def test_nonzero_start_tick_records_real_charge_duration(self):
        self.tick(100)
        spell = self.pre()
        self.tick(500)
        self.core.command(11, 'common10000', None)
        self.assertEqual(spell.final_charged_time, 400)

    def test_real_silence_refunds_unprotected_precast_and_level1_preserves_it(self):
        with patch.dict(kit_core.SPELLS[10000], charge_immune_effect=0):
            spell = self.pre()
            source = kit_core.Spell(100121, 'spl2', 999, caster_guid=16)
            self.core.add_buff(self.hero, 1011064, source, 0)
            self.assertIsNone(self.kit.cur_spell)
            self.assertEqual(self.hero.mana, 80)
            self.assertEqual(spell.status, 0)

    def test_main_qwer_default_immunity_uses_real_control_buff_and_is_deleted_on_end(self):
        with patch.dict(kit_core.SPELLS[10000], casting_immune_effect=None):
            spell = self.pre()
            self.core.command(11, 'common10000', None)
            self.assertEqual(self.kit.immunes, {spell.guid: 1})
            source = kit_core.Spell(100121, 'spl2', 999, caster_guid=16)
            self.core.add_buff(self.hero, 1011064, source, 0)
            self.assertIs(self.kit.cur_spell, spell)
            self.assertEqual(self.hero.active_combat_effects, {'silence'})
            self.core.end(11)
            self.assertFalse(self.kit.immunes)

    def test_charge_interrupt_cast_promotes_instead_of_refunding(self):
        with patch.dict(kit_core.SPELLS[10000], charge_interrupt_cast=True, charge_immune_effect=0):
            spell = self.pre()
            source = kit_core.Spell(100121, 'spl2', 999, caster_guid=16)
            self.core.add_buff(self.hero, 1011064, source, 0)
            self.assertIs(self.kit.cur_spell, spell)
            self.assertEqual(spell.status, 2)
            self.assertEqual(self.hero.mana, 60)

    def test_actual_input5_pre_and_action3_release_use_same_cast(self):
        movement = SimpleNamespace(unit_guid=11, actor_guid=self.hero.actor_guid)
        result = kit_input.receive(request(unit_ref(11), 5, [10000, 'common10000', PRE, False], False, 489), movement, self.combat)
        self.assertTrue(result['applied'])
        spell = self.kit.cur_spell
        result = kit_input.receive(request(unit_ref(11), 3, [10000, 'common10000', None, ''], False, 489), movement, self.combat)
        self.assertTrue(result['applied'])
        self.assertIs(self.kit.cur_spell, spell)
        self.assertEqual(spell.status, 2)

    def test_legacy_charge_input2_and_restore_cancel_are_validated(self):
        movement = SimpleNamespace(unit_guid=11, actor_guid=self.hero.actor_guid)
        self.assertTrue(kit_input.receive(request(unit_ref(11), 5, ['common10000', PRE], False, 489), movement, self.combat)['applied'])
        self.assertTrue(kit_input.receive(request(unit_ref(11), 5, [10000, 'common10000', CANCEL, True], False, 489), movement, self.combat)['applied'])
        self.assertEqual(self.kit.cooldowns[10000], 500)

    def test_input_mismatched_id_and_foreign_unit_cannot_mutate_cast(self):
        movement = SimpleNamespace(unit_guid=11, actor_guid=self.hero.actor_guid)
        with patch.dict(kit_core.SPELLS[10000], server_check_spell_id=True):
            before = self.combat.guids.next_guid, len(self.combat.events)
            result = kit_input.receive(request(unit_ref(11), 5, [10001, 'common10000', PRE, False], False, 489), movement, self.combat)
            self.assertEqual(result['ignored_reason'], 'spell_id_mismatch')
            self.assertEqual((self.combat.guids.next_guid, len(self.combat.events)), before)
        with self.assertRaises(ValueError):
            kit_input.receive(request(unit_ref(16), 5, [10000, 'common10000', PRE, False], False, 489), movement, self.combat)

    def test_native_speed_and_release_geometry_remain_refused(self):
        with patch.dict(kit_core.SPELLS[10000], charge_speed=0):
            with self.assertRaisesRegex(UnsupportedCombat, 'variable-speed'):
                self.pre()
            self.assertIsNone(self.kit.cur_spell)
        spell = self.pre()
        before = self.hero.mana, spell.status, len(self.combat.events)
        with self.assertRaisesRegex(UnsupportedCombat, 'geometry'):
            self.core.lifecycle.main(11, spell, (1, 2))
        self.assertEqual((self.hero.mana, spell.status, len(self.combat.events)), before)

    def test_wire_channel_offset_cancel_and_main_are_source_shapes(self):
        self.pre()
        self.core.command(11, 'common10000', None, charge_type=CANCEL)
        got = events(self.combat)
        self.assertIn(('NotifySpellChannelOffset', [unit_ref(11), 'common10000', 0, 152]), got)
        self.assertIn(('NotifySpellCancelPreCast', ['common10000', 107]), got)
        self.assertIn(('NotifySpellChannel', [unit_ref(11), 1000, 0, 500, True, 0, 90]), got)

    def test_death_removes_charge_guide_and_cast_immunity(self):
        self.pre()
        self.hero.is_dead = True
        self.core.died(11)
        self.assertIsNone(self.kit.cur_spell)
        self.assertFalse(self.kit.immunes)
        self.assertNotIn(126, self.kit.buffs)


if __name__ == '__main__':
    unittest.main()
