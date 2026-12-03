"""Forbid token lifecycle and source cost boundaries on the existing recall cast entry."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class KitCasting(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.casting = self.core.casting
        self.spell = kit_core.Spell(10000, 'common10000', 999)

    def tearDown(self):
        self.combat.close()

    def test_timed_forbids_expire_only_their_tokens_and_notify_privately(self):
        first = self.casting.set_forbid(11, 'common10000', duration=1000)
        second = self.casting.set_forbid(11, 'common10000', duration=2000)
        self.assertNotEqual(first, second)
        before = self.combat.guids.next_guid, self.core.snapshot()['timers']
        self.assertEqual(self.core.command(11, 'common10000', None), 'forbidden')
        self.assertEqual((self.combat.guids.next_guid, self.core.snapshot()['timers']), before)
        self.combat.tick = 1000
        self.core.advance(1000)
        self.assertEqual(self.core.heroes[11].forbids['common10000'], {second})
        self.combat.tick = 2000
        self.core.advance(2000)
        self.assertFalse(self.casting.is_forbidden(11, self.spell))
        self.assertEqual([name for name, _ in events(self.combat)],
                         ['NotifySpellForbid', 'NotifySpellForbid', 'NotifyCancelSpellForbid', 'NotifyCancelSpellForbid'])
        self.assertEqual(set(self.combat.event_recipients.values()), {11})

    def test_global_precedes_key_presence_exemption_and_clear_all_still_notifies(self):
        self.casting.set_forbid(11, 10000)
        with patch.dict(kit_core.SPELLS[10000], cannot_forbid2=False):
            self.assertFalse(self.casting.is_forbidden(11, self.spell))
            self.casting.set_forbid(11, None)
            self.assertTrue(self.casting.is_forbidden(11, self.spell))
        self.casting.cancel_forbid(11, None)
        self.casting.cancel_forbid(11, 10000)
        start = len(self.combat.events)
        self.casting.cancel_forbid(11, 10000)
        self.assertEqual(events(self.combat, start)[0][0], 'NotifyCancelSpellForbid')
        self.assertFalse(self.core.heroes[11].forbids)

    def test_parent_tile_exemption_and_scaled_timers_stay_gated(self):
        with patch.dict(kit_core.SPELLS[10000], cannot_forbid=True):
            with self.assertRaises(UnsupportedCombat):
                self.casting.is_forbidden(11, self.spell)
        self.hero.time_rate = .5
        before = self.combat.guids.next_guid, len(self.combat.events), list(self.core.timers)
        with self.assertRaises(UnsupportedCombat):
            self.casting.set_forbid(11, 10000, duration=1000)
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events), self.core.timers), before)

    def test_mana_cost_boundary_and_cast_packet_contains_post_cost_resource(self):
        self.casting.set_cost(11, 10000, 50)
        self.hero.mana = 49
        self.assertEqual(self.core.command(11, 'common10000', None), 'insufficient_resource')
        self.assertIsNone(self.core.heroes[11].cur_spell)
        self.hero.mana = 50
        start = len(self.combat.events)
        self.assertEqual(self.core.command(11, 'common10000', None), 'started')
        args = next(args for name, args in events(self.combat, start) if name == 'NotifySpellStart')
        self.assertEqual((self.hero.mana, args[5]), (0, 0))
        self.assertEqual(self.core.heroes[11].cur_spell.custom['real_cost'], 50)
        self.assertNotIn('NotifyUnitMana', [name for name, _ in events(self.combat, start)])

    def test_health_strict_boundary_and_percentage_uses_current_health(self):
        with patch.dict(kit_core.SPELLS[10000], cost_type=kit_core.E['ECostType']['HEALTH']):
            self.casting.set_cost(11, 10000, self.hero.health)
            self.assertFalse(self.casting.check_resource(11, self.spell))
            self.casting.set_cost(11, 10000, .5)
            before = self.hero.health
            self.assertTrue(self.casting.check_resource(11, self.spell))
            self.assertEqual(self.casting.consume_cost(11, self.spell), before / 2)
            self.assertEqual(self.hero.health, before / 2)
            self.assertEqual(self.spell.custom['real_cost'], before / 2)

    def test_override_cost_subtracts_directly_without_clamp_or_real_cost_assignment(self):
        with patch.dict(kit_core.SPELLS[10000], cost_type=kit_core.E['ECostType']['ENERGY']):
            self.hero.resource = 5
            self.casting.consume_cost(11, self.spell, cost=10, notify=True)
            self.assertEqual(self.hero.resource, -5)
            self.assertNotIn('real_cost', self.spell.custom)
            self.assertEqual(events(self.combat)[-1][0], 'NotifyUnitResource')

    def test_cost_hook_refusal_precedes_all_cast_state_and_guid_changes(self):
        self.core.subscribe(self.core.heroes[11], 'ON_SPELL_COST_RESOURCE', 'x', lambda **_: self.fail('unported callback'))
        before = self.combat.guids.next_guid, len(self.combat.events), self.hero.status, dict(self.core.heroes[11].cooldowns)
        with self.assertRaises(UnsupportedCombat):
            self.core.command(11, 'common10000', None)
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events), self.hero.status, self.core.heroes[11].cooldowns), before)
        self.assertIsNone(self.core.heroes[11].cur_spell)

    def test_non_cost_bypasses_affordability_and_preserves_resources(self):
        self.casting.set_cost(11, 10000, 1000)
        self.hero.spell_non_cost, self.hero.mana = True, 1
        self.assertTrue(self.casting.check_resource(11, self.spell))
        self.assertEqual(self.casting.consume_cost(11, self.spell), 0)
        self.assertEqual(self.hero.mana, 1)

    def test_late_cost_hook_aborts_start_without_ghost_spell_or_cooldown(self):
        kit = self.core.heroes[11]
        kit.cooldowns[10000], kit.cooldown_starts[10000] = -1, -10
        def add_cost_hook(**_):
            self.core.subscribe(kit, 'ON_SPELL_COST_RESOURCE', 'late', lambda **_: None)
        self.core.subscribe(kit, 'ON_SPELL_ENTER_CD', 'register', add_cost_hook)
        before = (self.hero.status, self.hero.mana, dict(kit.cooldowns), dict(kit.cooldown_starts),
                  dict(kit.amounts), list(self.core.timers), len(self.combat.events))
        allocated = self.combat.guids.next_guid
        with self.assertRaises(UnsupportedCombat):
            self.core.command(11, 'common10000', None)
        self.assertEqual((self.hero.status, self.hero.mana, kit.cooldowns, kit.cooldown_starts,
                          kit.amounts, self.core.timers, len(self.combat.events)), before)
        self.assertIsNone(kit.cur_spell)
        self.assertGreater(self.combat.guids.next_guid, allocated)
        kit.hooks.clear()
        self.assertEqual(self.core.command(11, 'common10000', None), 'started')

    def test_cooldown_callback_exception_aborts_start_and_propagates(self):
        kit = self.core.heroes[11]
        def broken(**_):
            raise RuntimeError('callback failure')
        self.core.subscribe(kit, 'ON_SPELL_ENTER_CD', 'broken', broken)
        status = self.hero.status
        with self.assertRaisesRegex(RuntimeError, 'callback failure'):
            self.core.command(11, 'common10000', None)
        self.assertIsNone(kit.cur_spell)
        self.assertEqual(self.hero.status, status)
        self.assertEqual((kit.cooldowns, kit.cooldown_starts, self.core.timers, self.combat.events), ({}, {}, [], []))

    def test_successful_cooldown_hook_sees_active_spell_before_cost_and_packet(self):
        kit = self.core.heroes[11]
        self.hero.mana = 100
        def reduce(event_cooldown, event_reduce_list, **_):
            self.assertEqual((kit.cur_spell.spell_id, self.hero.status, self.hero.mana),
                             (10000, kit_core.STATUS['SPELL'], 100))
            self.assertEqual(event_cooldown, 1000)
            event_reduce_list.append(100)
        self.core.subscribe(kit, 'ON_SPELL_ENTER_CD', 'reduce', reduce)
        with patch.dict(kit_core.SPELLS[10000], cooldown=1000, cost_value=25):
            self.assertEqual(self.core.command(11, 'common10000', None), 'started')
        self.assertEqual((kit.cooldowns[10000], self.hero.mana), (900, 75))
        args = next(args for name, args in events(self.combat) if name == 'NotifySpellStart')
        self.assertEqual((args[3], args[5]), (900, 7500))

    def test_charged_cast_callback_gate_precedes_guid_charge_and_timer_mutation(self):
        kit = self.core.heroes[11]
        kit.amounts['common10000'] = 1
        self.core.subscribe(kit, 'ON_SPELL_AMOUNT_CHANGE', 'late', lambda **_: None)
        before = self.combat.guids.next_guid, len(self.combat.events), self.hero.status
        with patch.dict(kit_core.SPELLS[10000], cooldown_amount=2, amount_time=1000):
            with self.assertRaises(UnsupportedCombat):
                self.core.command(11, 'common10000', None)
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events), self.hero.status), before)
        self.assertEqual((kit.amounts, kit.cur_spell, self.core.timers), ({'common10000': 1}, None, []))

    def test_cooldown_callback_cannot_introduce_unported_charge_callback_mid_start(self):
        kit = self.core.heroes[11]
        kit.amounts['common10000'] = 1
        def register(**_):
            self.core.subscribe(kit, 'ON_SPELL_AMOUNT_CHANGE', 'late', lambda **_: None)
        self.core.subscribe(kit, 'ON_SPELL_ENTER_CD', 'register', register)
        status = self.hero.status
        with patch.dict(kit_core.SPELLS[10000], cooldown_amount=2, amount_time=1000):
            with self.assertRaises(UnsupportedCombat):
                self.core.command(11, 'common10000', None)
        self.assertEqual((kit.cur_spell, self.hero.status, kit.cooldowns, kit.amounts, self.core.timers, self.combat.events),
                         (None, status, {}, {'common10000': 1}, [], []))


if __name__ == '__main__':
    unittest.main()
