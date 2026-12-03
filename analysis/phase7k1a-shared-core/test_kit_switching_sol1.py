"""Default source QWER switching, cooldowns, return and fail-closed domains."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase7k2-roster-shell'))
from test_kit_core_v2 import match, events
from test_roster_runtime import combat_for
from server.combat_gateway.kit_core import SPELLS
from server.combat_gateway.combat_damage import UnsupportedCombat
import switch_source_sol1 as evidence


class DefaultSwitch(unittest.TestCase):
    def captain(self):
        combat, _ = match()
        self.addCleanup(combat.close)
        combat.kits.learn(11, 'spl2')
        return combat, combat.kits, combat.kits.heroes[11]

    def roster(self, hid, slot):
        combat = combat_for([hid])
        self.addCleanup(combat.close)
        combat.enable_kits()
        combat.economy.add_unit_exp(combat.heroes[11], 10 ** 8)
        combat.kits.learn(11, slot)
        return combat, combat.kits, combat.kits.heroes[11]

    def test_source_flags_regenerate(self):
        value = evidence.derive()
        self.assertEqual(value, json.loads(evidence.TARGET.read_text()))
        self.assertEqual({key: value[key] for key in ('spells', 'opcode')},
                         json.loads(evidence.PRODUCTION.read_text()))

    def test_captain_default_three_second_return_wire_and_event_order(self):
        combat, core, kit = self.captain()
        seen = []
        core.subscribe(kit, 'ON_SWITCH_SPELL', 'switch', lambda **kw: seen.append(kw['event_switch_spell'].spell_id))
        core.subscribe(kit, 'ON_AUTO_SWITCH_BACK', 'auto', lambda **kw: seen.append(('auto', kw['event_pre_switch_id'])))
        start = len(combat.events)
        spell = core.switching.switch(11, 'spl2')
        self.assertEqual((spell.spell_id, kit.slots['spl2']), (100161, 100161))
        self.assertTrue(core.switching.has_switched(11, 'spl2'))
        wire = events(combat, start)[0]
        self.assertEqual(wire[0], 'NotifyUISwitchSpell')
        self.assertEqual(wire[1][1:], ['spl2', 100161, SPELLS[100161].get('distance', 0), 3000, 0, 94])
        combat.tick = 2999
        core.advance(combat.tick)
        self.assertEqual(kit.slots['spl2'], 100161)
        combat.tick = 3000
        core.advance(combat.tick)
        self.assertEqual(kit.slots['spl2'], 100121)
        self.assertFalse(core.switching.has_switched(11, 'spl2'))
        self.assertFalse(core.switching.timers)
        self.assertEqual(seen, [100161, 100121, ('auto', 100161)])
        self.assertIsNone(kit.cur_spell)

    def test_manual_switch_back_cancels_old_timer(self):
        combat, core, kit = self.captain()
        core.switching.switch(11, 'spl2')
        timer = next(iter(core.switching.timers.values()))
        combat.tick = 500
        core.switching.switch(11, 'spl2')
        self.assertEqual(kit.slots['spl2'], 100121)
        self.assertNotIn(timer, [row[1] for row in core.timers])
        count = len(combat.events)
        combat.tick = 3500
        core.advance(combat.tick)
        self.assertEqual(len(combat.events), count)

    def test_upgrade_while_switched_returns_current_source_level(self):
        combat, core, kit = self.captain()
        combat.economy.add_unit_exp(combat.heroes[11], 10 ** 8)
        core.switching.switch(11, 'spl2')
        self.assertTrue(core.learn(11, 'spl2'))
        self.assertEqual(kit.slots['spl2'], 100162)
        self.assertIn(100122, kit.switches)
        combat.tick = 3000
        core.advance(combat.tick)
        self.assertEqual(kit.slots['spl2'], 100122)
        self.assertFalse(core.switching.has_switched(11, 'spl2'))

    def test_existing_primary_cooldown_runs_during_captain_switch(self):
        combat, core, kit = self.captain()
        core.start_cooldown(11, 100121, notify=False)
        core.switching.switch(11, 'spl2')
        combat.tick = 3000
        core.advance(combat.tick)
        self.assertEqual(kit.cooldowns[100121] - combat.tick, 3000)

    def test_source_shared_cooldown_copies_start_and_end(self):
        combat, core, kit = self.roster(1003, 'spl1')
        combat.tick = 100
        core.start_cooldown(11, 100311, 2000, notify=False)
        core.switching.switch(11, 'spl1')
        self.assertEqual(kit.slots['spl1'], 100371)
        self.assertEqual(kit.cooldown_starts[100371], 100)
        self.assertEqual(kit.cooldowns[100371], 2100)
        core.switching.cancel(11, 'spl1')
        self.assertEqual(kit.slots['spl1'], 100311)

    def test_source_gcd_delays_auto_return_and_restarts_primary_cooldown(self):
        combat, core, kit = self.roster(1008, 'spl2')
        core.switching.switch(11, 'spl2')
        self.assertEqual(kit.slots['spl2'], 100861)
        self.assertEqual(kit.cooldowns[100861], 100)
        combat.tick = 199
        core.advance(combat.tick)
        self.assertEqual(kit.slots['spl2'], 100861)
        combat.tick = 200
        core.advance(combat.tick)
        self.assertEqual(kit.slots['spl2'], 100821)
        self.assertEqual(kit.cooldowns[100821] - combat.tick, SPELLS[100821]['cooldown'])

    def test_unsupported_slots_and_scaled_clock_refuse_before_mutation(self):
        combat, core, kit = self.captain()
        for slot, rate in (('atk1', 1), ('splp', 1), ('spl2', .5)):
            combat.heroes[11].time_rate = rate
            before = deepcopy(kit), len(combat.events), combat.guids.next_guid
            with self.assertRaises(UnsupportedCombat):
                core.switching.switch(11, slot)
            self.assertEqual((kit, len(combat.events), combat.guids.next_guid), before)
        combat.heroes[11].time_rate = 1

    def test_absent_variant_and_cancel_without_switch_are_side_effect_free(self):
        combat, core, kit = self.captain()
        before = deepcopy(kit), len(combat.events), combat.guids.next_guid
        self.assertIsNone(core.switching.switch(11, 'spl1'))
        self.assertFalse(core.switching.cancel(11, 'spl2'))
        self.assertEqual((kit, len(combat.events), combat.guids.next_guid), before)

    def test_close_removes_pending_return_and_objects(self):
        combat, core, kit = self.captain()
        core.switching.switch(11, 'spl2')
        core.close()
        self.assertFalse(core.switching.timers)
        self.assertFalse(core.switching.objects)
        self.assertFalse(core.timers)
        with self.assertRaises(UnsupportedCombat):
            core.switching.switch(11, 'spl2')

    def test_event_errors_log_continue_and_unsubscribed_callbacks_are_skipped(self):
        combat, core, kit = self.captain()
        seen = []
        def first(**kw):
            core.unsubscribe(kit, 'ON_SWITCH_SPELL', 'removed')
            raise RuntimeError('source ordinary subscriber failure')
        core.subscribe(kit, 'ON_SWITCH_SPELL', 'first', first)
        core.subscribe(kit, 'ON_SWITCH_SPELL', 'removed', lambda **kw: seen.append('removed'))
        core.subscribe(kit, 'ON_SWITCH_SPELL', 'last', lambda **kw: seen.append('last'))
        with self.assertLogs('server.combat_gateway.kit_core', level='ERROR'):
            core.switching.switch(11, 'spl2')
        self.assertEqual(seen, ['last'])
        self.assertEqual(kit.slots['spl2'], 100161)

    def test_coverage_refusal_in_event_propagates(self):
        combat, core, kit = self.captain()
        def refused(**kw):
            raise UnsupportedCombat('unported switch consumer')
        core.subscribe(kit, 'ON_SWITCH_SPELL', 'unsupported', refused)
        with self.assertRaises(UnsupportedCombat):
            core.switching.switch(11, 'spl2')
        self.assertEqual(kit.slots['spl2'], 100161)
        self.assertTrue(core.switching.timers)

    def test_dead_hero_return_continues_on_neutral_source_clock(self):
        combat, core, kit = self.captain()
        core.switching.switch(11, 'spl2')
        combat.heroes[11].is_dead = True
        combat.tick = 3000
        core.advance(combat.tick)
        self.assertEqual(kit.slots['spl2'], 100121)

    def test_real_match_scheduler_returns_captain_variant(self):
        combat, runtime = match()
        self.addCleanup(combat.close)
        core, kit = combat.kits, combat.kits.heroes[11]
        core.learn(11, 'spl2')
        core.switching.switch(11, 'spl2')
        for tick in range(66, 3169, 66):
            runtime.advance_to(tick)
        self.assertGreaterEqual(combat.tick, 3000)
        self.assertEqual(kit.slots['spl2'], 100121)
        self.assertFalse(core.switching.timers)
        self.assertEqual([args[2] for name, args in events(combat) if name == 'NotifyUISwitchSpell'],
                         [100161, 100121])


if __name__ == '__main__':
    unittest.main()
