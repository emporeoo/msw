"""Cooldown and charge lifecycle against pinned source rows, without porting another kit."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase7k0-kit-contract'))
import source
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class CooldownAmounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = source.merged('SpellProto')

    def setUp(self):
        self.combat, self.runtime = match()
        self.core = self.combat.kits
        self.kit = self.core.heroes[11]
        self.hero = self.combat.heroes[11]

    def tearDown(self):
        self.combat.close()

    def charge_fixture(self):
        self.rows_patch = patch.dict(kit_core.SPELLS, {i: self.rows[i] for i in range(101321, 101328)})
        self.rows_patch.start()
        self.addCleanup(self.rows_patch.stop)
        self.kit.slots['spl2'] = 101321
        self.hero.spell_lv_dict['spl2'] = 1
        return kit_core.Spell(101321, 'spl2', 100000)

    def advance(self, tick):
        self.combat.tick = tick
        self.core.advance(tick)

    def test_start_old_id_resolves_to_current_and_upgrade_retains_remaining_time(self):
        self.core.learn(11, 'spl2')
        self.combat.tick = 1000
        self.core.start_cooldown(11, 100121, notify=False)
        self.hero.level, self.hero.spell_point = 3, 1
        self.combat.tick = 2000
        self.core.learn(11, 'spl2')
        self.assertEqual(self.kit.cooldowns[100122], 7000)
        self.assertEqual(self.kit.cooldown_starts[100122], 2000)
        self.assertEqual(self.core.current_spell_id(11, 100121), 100122)
        start = len(self.combat.events)
        self.core.start_cooldown(11, 100121, cooldown=3000)
        self.assertEqual(events(self.combat, start)[0][1][1:4], [100122, 'spl2', 3000])

    def test_reduction_shifts_both_times_reset_is_silent_and_old_reduce_is_noop(self):
        self.core.learn(11, 'spl2')
        self.combat.tick = 1000
        self.core.start_cooldown(11, 100121, notify=False)
        start = len(self.combat.events)
        self.core.reduce_cooldown(11, 100121, 1500)
        self.assertEqual((self.kit.cooldown_starts[100121], self.kit.cooldowns[100121]), (-500, 5500))
        self.assertEqual(events(self.combat, start)[0][1][1:], [100121, 'spl2', 1500, kit_core.OP['NotifySpellReduceCooldown']])
        self.assertEqual(self.combat.event_recipients[start], 11)
        start = len(self.combat.events)
        self.core.reset_cooldown(11, 100121)
        self.assertEqual(self.kit.cooldowns[100121], 0.0)
        self.assertEqual(len(self.combat.events), start)
        self.core.reduce_cooldown(11, 999999, 50)
        self.assertEqual(len(self.combat.events), start)
        before = dict(self.kit.cooldowns)
        with self.assertRaises(UnsupportedCombat):
            self.core.reset_cooldown(11, None)
        self.assertEqual(self.kit.cooldowns, before)

    def test_source_normal_and_equipment_shared_keys(self):
        normal = sorted(i for i, r in self.rows.items() if r.get('spell_type') == kit_core.E['ESpellType']['NORMAL'])[:2]
        equipment = sorted(i for i, r in self.rows.items() if r.get('spell_type') == kit_core.E['ESpellType']['EQUIP'] and 'mutex' not in r)[:2]
        # No recovered equipment row sets mutex; exercise that explicit source branch synthetically.
        mutex = 999990
        reference = {i: self.rows[i] for i in normal + equipment}
        reference[mutex] = dict(self.rows[equipment[0]], mutex=90007)
        with patch.dict(kit_core.SPELLS, reference):
            self.assertEqual([self.core.cooldown_key(i) for i in normal], ['atk', 'atk'])
            self.assertEqual([self.core.cooldown_key(i) for i in equipment], ['equip_spell', 'equip_spell'])
            self.assertEqual(self.core.cooldown_key(mutex), 90007)
            self.kit.slots['atk1'], self.kit.slots['atk2'] = normal
            self.core.start_cooldown(11, normal[0], cooldown=1000, notify=False)
            self.core.reduce_cooldown(11, normal[1], 400, notify=False)
            self.assertEqual(self.kit.cooldowns['atk'], 600)

    def test_consumption_and_two_serial_recharges_publish_source_amounts(self):
        spell = self.charge_fixture()
        self.core.set_spell_amount(11, 'spl2', 2, spell.spell_id)
        self.assertEqual(self.core.consume_spell_amount(11, spell), 1)
        self.assertEqual(self.core.consume_spell_amount(11, spell), 0)
        self.assertEqual(len(self.core.timers), 1)
        self.advance(6999)
        self.assertEqual(self.core.spell_amount(11, spell.spell_id, 'spl2'), 0)
        self.advance(7000)
        self.assertEqual(self.core.spell_amount(11, spell.spell_id, 'spl2'), 1)
        self.assertEqual(len(self.core.timers), 1)
        self.advance(14000)
        self.assertEqual(self.core.spell_amount(11, spell.spell_id, 'spl2'), 2)
        self.assertIsNone(self.kit.amount_timer)
        self.assertEqual(self.kit.amount_locks, [])
        self.assertEqual(events(self.combat)[-1][1][1:4], [2, 101321, True])

    def test_recharge_follows_slot_upgrade_after_original_duration(self):
        spell = self.charge_fixture()
        self.core.set_spell_amount(11, 'spl2', 0, spell.spell_id)
        self.core.touch_amount_timer(11, spell.spell_id)
        self.kit.slots['spl2'] = 101322
        self.advance(7000)
        self.assertEqual(self.kit.amounts['spl2'], 1)
        self.advance(13500)
        self.assertEqual(self.kit.amounts['spl2'], 2)
        self.assertEqual(events(self.combat)[-1][1][2], 101322)

    def test_amount_reduction_caps_to_one_ms_and_cancels_old_timer(self):
        spell = self.charge_fixture()
        self.core.set_spell_amount(11, 'spl2', 0, spell.spell_id)
        self.core.touch_amount_timer(11, spell.spell_id)
        self.advance(1000)
        self.core.reduce_amount_cooldown(11, 'spl2', 10000)
        self.assertEqual(len(self.core.timers), 1)
        self.assertEqual(self.core.timers[0][0], 1001)
        self.advance(1001)
        self.assertEqual(self.kit.amounts['spl2'], 1)
        self.advance(7000)
        self.assertEqual(self.kit.amounts['spl2'], 1)
        self.advance(8001)
        self.assertEqual(self.kit.amounts['spl2'], 2)

    def test_set_amount_start_clamps_timer_but_not_source_notification_argument(self):
        spell = self.charge_fixture()
        self.core.set_spell_amount(11, 'spl2', -8, spell.spell_id)
        self.assertEqual(self.kit.amounts['spl2'], 0)
        self.core.set_amount_start(11, 'spl2', 9900, spell.spell_id)
        self.assertEqual(self.core.timers[0][0], 1)
        self.assertEqual(events(self.combat)[-1][1][1], 9900)
        self.advance(1)
        self.assertEqual(self.kit.amounts['spl2'], 1)
        self.core.set_spell_amount(11, 'spl2', 100, spell.spell_id)
        self.assertEqual(self.kit.amounts['spl2'], 2)

    def test_close_discards_charge_timers_and_gameover_does_not_grant_charge(self):
        spell = self.charge_fixture()
        self.core.set_spell_amount(11, 'spl2', 0, spell.spell_id)
        self.core.touch_amount_timer(11, spell.spell_id)
        self.runtime.over_tick = 10
        self.advance(7000)
        self.assertEqual(self.kit.amounts['spl2'], 0)
        self.core.close()
        self.assertEqual(self.core.timers, [])


if __name__ == '__main__':
    unittest.main()
