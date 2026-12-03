"""Actual periodic DOT buff rows through the shared timer/damage/debuff lifecycle."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_final_damage_impl2 import FinalDamage
from server.combat_gateway.kit_core import BUFFS
from server.combat_gateway.combat_damage import UnsupportedCombat
import dot_callback_source_c3 as evidence


class DotCallbacks(unittest.TestCase):
    setUp = FinalDamage.setUp
    sub = FinalDamage.sub

    def add(self, buff_id=1021131, spell=None):
        return self.core.add_buff(self.victim, buff_id, spell or self.spell, 0)

    def advance(self, tick):
        self.combat.tick = tick
        self.core.advance(tick)

    def test_source_rows_regenerate_and_speed_rows_stay_unloaded(self):
        data = evidence.derive()
        self.assertEqual(data, json.loads(evidence.TARGET.read_text()))
        self.assertEqual(set(data['blocked']), {'1010041101', '1010041201'})
        self.assertTrue(all(BUFFS[int(key)] == row for key, row in data['buffs'].items()))
        self.assertTrue(all(int(key) not in BUFFS for key in data['blocked']))

    def test_each_rank_ticks_at_source_interval_and_expires_without_final_hit(self):
        for buff_id, base in zip(range(1021131, 1021136), (80, 100, 120, 140, 160)):
            with self.subTest(buff_id=buff_id):
                offset = self.combat.tick
                self.victim.health = self.victim.max_health
                before = self.victim.health
                buff = self.add(buff_id)
                for tick in (999, 1000, 2000, 3000, 4000):
                    self.advance(offset + tick)
                expected = int(base * 500 / (500 + self.victim.attributes.effective('mgc_resist')))
                self.assertEqual(before - self.victim.health, expected * 4)
                self.assertTrue(buff.is_released)
                self.advance(offset + 5000)

    def test_tick_preserves_original_spell_and_dot_debuff_subtype(self):
        seen = []
        self.sub(12, 'ON_TAKE_DAMAGE', lambda args: seen.append(dict(args)))
        self.add()
        self.advance(1000)
        self.assertEqual(len(seen), 2)
        self.assertIs(seen[0]['event_spell'], self.spell)
        self.assertEqual(seen[0]['event_sub_type'], 6)
        self.assertTrue(seen[0]['event_is_debuff'])
        self.assertTrue(seen[0]['weather_dot'])
        self.assertFalse(self.combat.damage_batch[-1][6])
        self.assertNotIn('NotifyVisionBlown', [name for name, _ in self.combat.events])

    def test_debuff_proxy_can_veto_before_guid_timer_and_notifications(self):
        seen = []
        def veto(args):
            seen.append(args['event_buff_id'])
            args['event_proxy_list'].append(False)
        self.sub(12, 'ON_BEFORE_DEBUFF', veto)
        before = self.combat.guids.next_guid, len(self.combat.events)
        self.assertIsNone(self.add())
        self.assertEqual(seen, [1021131])
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events)), before)
        self.assertFalse(self.core.coroutines.tasks)

    def test_invincible_target_rejects_debuff_after_before_debuff_event(self):
        self.victim.invincible = True
        seen = []
        self.sub(12, 'ON_BEFORE_DEBUFF', lambda args: seen.append(args['event_buff_id']))
        before = self.combat.guids.next_guid, len(self.combat.events)
        self.assertIsNone(self.add())
        self.assertEqual(seen, [1021131])
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events)), before)
        self.assertFalse(self.core.coroutines.tasks)

    def test_post_debuff_events_follow_owned_buff_creation(self):
        seen = []
        for guid, event in ((12, 'ON_ADDED_DEBUFF'), (11, 'ON_ADD_DEBUFF')):
            self.sub(guid, event, lambda args, event=event: seen.append((event, dict(args))))
        self.add()
        self.assertEqual([event for event, _ in seen], ['ON_ADDED_DEBUFF', 'ON_ADD_DEBUFF'])
        self.assertIs(seen[1][1]['event_target'], self.victim)

    def test_periodic_damage_veto_keeps_buff_but_suppresses_health_and_wire(self):
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: args['event_reduce_calc_lst'].append(0))
        buff = self.add()
        before = self.victim.health
        self.advance(1000)
        self.assertEqual(self.victim.health, before)
        self.assertFalse(self.combat.damage_batch)
        self.assertFalse(buff.is_released)

    def test_refresh_keeps_single_coroutine_and_original_tick_phase(self):
        buff = self.add()
        self.advance(500)
        tasks = set(self.core.coroutines.tasks)
        self.assertIs(self.add(), buff)
        self.assertEqual(set(self.core.coroutines.tasks), tasks)
        self.advance(1000)
        self.assertEqual(len(self.combat.damage_batch), 2)
        self.assertEqual(buff.expire, 4500)

    def test_cross_caster_replacement_releases_old_periodic_owner(self):
        old = self.add()
        self.advance(500)
        spell = type(self.spell)(100121, 'spl2', 1000, caster_guid=12)
        new = self.add(spell=spell)
        self.assertTrue(old.is_released)
        self.assertNotEqual(old.guid, new.guid)
        self.assertEqual(new.caster, 12)
        before = self.victim.health
        self.advance(1000)
        self.assertEqual(self.victim.health, before)
        self.advance(1500)
        self.assertLess(self.victim.health, before)

    def test_delayed_resume_has_no_catchup_burst(self):
        self.add()
        self.advance(1500)
        self.advance(2000)
        self.assertEqual(len(self.combat.damage_batch), 2)
        self.advance(2500)
        self.assertEqual(len(self.combat.damage_batch), 3)

    def test_deletion_suppresses_future_tick(self):
        buff = self.add()
        self.core.del_buff(self.victim, buff.buff_id, buff.guid)
        before = self.victim.health
        self.advance(1000)
        self.assertEqual(self.victim.health, before)
        self.assertFalse(self.core.coroutines.tasks)

    def test_immediate_damage_observer_deletion_stops_buff_creation_publication(self):
        self.sub(12, 'ON_TAKE_DAMAGE', lambda args: self.core.del_buff(self.victim, 1021131))
        mark = len(self.combat.events)
        self.assertIsNone(self.add())
        self.assertNotIn(1021131, self.core.heroes[12].buffs)
        self.assertNotIn('NotifyAddBuff', [name for name, _ in self.combat.events[mark:]])
        self.assertTrue(all(due == 1000 for due, _, _ in self.core.timers))
        self.advance(1000)
        self.assertFalse(self.core.coroutines.tasks)

    def test_death_tick_uses_existing_death_and_reward_owner_once(self):
        self.victim.health = 1
        buff = self.add()
        self.combat._drain_deaths()
        self.assertTrue(self.victim.is_dead)
        self.assertTrue(buff.is_released)
        self.assertEqual(len(self.combat.deaths), 1)
        before = self.attacker.gold
        self.advance(2000)
        self.combat._drain_deaths()
        self.assertEqual(self.attacker.gold, before)

    def test_literal_zero_physical_dot_retains_damage_minimum_one_and_deletes_cleanly(self):
        before = self.victim.health
        buff = self.add(3011610)
        self.assertEqual(before - self.victim.health, 1)
        self.advance(500)
        self.assertEqual(before - self.victim.health, 2)
        self.assertFalse(buff.is_released)
        self.core.del_buff(self.victim, buff.buff_id, buff.guid)
        self.advance(1000)
        self.assertEqual(before - self.victim.health, 2)

    def test_close_cancels_pending_dot_coroutine(self):
        self.add()
        self.combat.close()
        self.assertFalse(self.core.coroutines.tasks)
        self.assertFalse(self.core.timers)

    def test_changed_callback_configuration_refuses_before_buff_creation(self):
        before = self.combat.guids.next_guid, len(self.combat.events)
        with patch.dict(BUFFS[1021131], callback=dict(cd=1000, code='unsupported')):
            with self.assertRaises(UnsupportedCombat):
                self.add()
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events)), before)


del FinalDamage

if __name__ == '__main__':
    unittest.main()
