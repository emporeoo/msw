"""Unaccepted successor: amount hooks now supported; original shield suite preserved."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.basic_attack import Cast
from server.combat_gateway.combat_damage import ActionContext, UnsupportedCombat
from server.combat_gateway.kit_damage import KitDamage, attribute
from shield_source_sol2 import derive


class ShieldLifecycle(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = match()
        self.core = self.combat.kits
        self.hero, self.attacker = self.combat.heroes[11], self.combat.heroes[16]
        self.kit = self.core.heroes[11]
        self.damage = KitDamage(self.core)
        self.spell = kit_core.Spell(100121, 'spl2', 999)

    def tearDown(self):
        self.combat.close()

    def shield(self, value=100, kind=1, buff_id=1001512, amount=1, **values):
        proto = kit_core.BUFFS[buff_id]
        with patch.dict(proto, dict(shield=dict(type=kind, base=value), max_amount=3, **values)):
            return self.core.add_buff(self.hero, buff_id, None, 1000, amount=amount)

    def hit(self, value, kind=3):
        return self.damage.deal_damage(dict(type=kind, base=value), self.attacker,
                                       self.spell, [self.hero])

    def test_source_fingerprints_regenerate(self):
        self.assertEqual(derive(), json.loads(Path(__file__).with_name('shield_source_sol2.json').read_text()))

    def test_actual_1001512_source_value_and_queued_attribute_notify(self):
        expected = 45 + .5 * self.hero.attack_damage + 18 * self.hero.level
        buff = self.core.add_buff(self.hero, 1001512, self.spell, 3000)
        self.assertEqual(attribute(self.hero, 'shield'), expected)
        self.assertEqual(buff.shield_effects[0].attr_value, expected)
        self.combat.economy.flush_mods()
        self.assertIn('NotifyCombineUnitMod', [name for name, _ in self.combat.events])
        self.core.del_buff(self.hero, 1001512)
        self.assertEqual(attribute(self.hero, 'shield'), 0)

    def test_shield_enhancement_product(self):
        self.core.attributes.modify(self.hero, 'heal_shield_enhance', 'val', .5)
        self.core.attributes.modify(self.hero, 'shield_enhance', 'val', 1)
        self.shield()
        self.assertEqual(attribute(self.hero, 'shield'), 300)

    def test_physical_then_all_then_crystal_but_not_no_against(self):
        for bid, kind, value in ((1001112, 3, 20), (1001113, 1, 30),
                                 (1001114, 5, 40), (1001115, 4, 100)):
            self.shield(value, kind, bid)
        before = self.hero.health
        self.hit(100, 1)
        physical = int(100 * 500 / (500 + self.hero.armor))
        self.assertEqual(self.hero.health, before - max(physical - 90, 0))
        self.assertEqual(attribute(self.hero, 'shield_no_against'), 100)
        self.assertEqual(attribute(self.hero, 'shield_physical'), 0)

    def test_true_damage_skips_typed_shields(self):
        self.shield(20, 2, 1001112)
        self.shield(30, 3, 1001113)
        self.shield(40, 1, 1001114)
        before = self.hero.health
        self.assertEqual(self.hit(60)[0], 20)
        self.assertEqual(self.hero.health, before - 20)
        self.assertEqual(attribute(self.hero, 'shield_magic'), 20)
        self.assertEqual(attribute(self.hero, 'shield_physical'), 30)

    def test_magic_damage_skips_physical_shield(self):
        self.shield(200, 2, 1001112)
        self.shield(300, 3, 1001113)
        before = self.hero.health
        self.hit(100, 2)
        self.assertEqual(self.hero.health, before)
        self.assertLess(attribute(self.hero, 'shield_magic'), 200)
        self.assertEqual(attribute(self.hero, 'shield_physical'), 300)

    def test_newest_effect_absorbs_first_and_last_break_deletes_once(self):
        buff = self.shield(amount=2)
        calls = []
        self.core.subscribe(self.kit, 'ON_SHIELD_BREAK', 'break', lambda **kw: calls.append(kw))
        old, new = buff.shield_effects
        self.hit(120)
        self.assertIsNone(new.buff)
        self.assertEqual((old.attr_value, buff.amount), (80, 1))
        self.assertFalse(calls)
        self.hit(90)
        self.assertEqual(len(calls), 1)
        self.assertIs(calls[0]['event_buff'], buff)
        self.assertTrue(buff.is_released)
        self.assertNotIn(buff.buff_id, self.kit.buffs)
        self.assertEqual(attribute(self.hero, 'shield'), 0)

    def test_refresh_keeps_partly_spent_value_and_guid(self):
        buff = self.shield()
        self.hit(30)
        self.core.add_buff(self.hero, 1001512, None, 2000)
        self.assertIs(self.kit.buffs[1001512], buff)
        self.assertEqual(attribute(self.hero, 'shield'), 70)
        self.assertEqual(buff.expire, 2000)

    def test_amount_add_decrement_and_zero_delete_remove_owned_values(self):
        with patch.dict(kit_core.BUFFS[1001512], shield=dict(type=1, base=100), max_amount=3):
            buff = self.core.add_buff(self.hero, 1001512, None, 1000, amount=2)
            self.core.modify_buff_amount(self.hero, 1001512, add_amount=1)
            self.assertEqual(attribute(self.hero, 'shield'), 300)
            self.hit(50)
            self.core.modify_buff_amount(self.hero, 1001512, add_amount=-1)
            self.assertEqual(attribute(self.hero, 'shield'), 200)
            self.core.modify_buff_amount(self.hero, 1001512, amount=0)
            self.assertEqual(attribute(self.hero, 'shield'), 0)
            self.assertTrue(buff.is_released)
            self.assertFalse(self.core.timers)

    def test_expiry_and_death_remove_residual_shields(self):
        for die in (False, True):
            with self.subTest(die=die):
                buff = self.shield()
                self.hit(20)
                if die:
                    self.hero.is_dead = True
                    self.core.died(11)
                else:
                    self.combat.tick += 1000
                    self.core.advance(self.combat.tick)
                self.assertTrue(buff.is_released)
                self.assertEqual(attribute(self.hero, 'shield'), 0)
                self.assertFalse(any(self.kit.shields.values()))

    def test_fully_absorbed_damage_breaks_recall_and_sends_absorb_text(self):
        self.hero.x = self.hero.z = -100
        self.core.command(11, 'common10000', None)
        self.shield()
        before = self.hero.health
        self.hit(20)
        self.assertEqual(self.hero.health, before)
        self.assertIsNone(self.kit.cur_spell)
        self.assertIn('NotifyCombatText', [name for name, _ in self.combat.events])

    def test_partial_absorption_reaches_wire_touch_flag(self):
        self.shield(20)
        self.hit(30)
        self.combat._flush_damage()
        batch = next(frame for name, frame in events(self.combat) if name == 'NotifyDamageList')
        self.assertIs(batch[0][0][7], True)

    def test_regular_shields_precede_inherent_resource_and_vamp_uses_original_damage(self):
        self.shield(30)
        self.core.attributes.modify(self.hero, 'max_res', 'val', 500)
        self.hero.res_type, self.hero.resource = 5, 50
        self.core.attributes.modify(self.attacker, 'all_vamp', 'val', .5)
        self.attacker.health -= 100
        before = self.hero.health, self.attacker.health
        self.damage.deal_damage(dict(type=3, base=100, is_aoe=False), self.attacker,
                                self.spell, [self.hero])
        self.assertEqual((self.hero.health, self.hero.resource, self.attacker.health),
                         (before[0] - 20, 0, before[1] + 50))

    def test_preview_does_not_spend_or_publish(self):
        buff = self.shield()
        before = self.hero.health, len(self.combat.events), len(self.core.timers)
        for _ in range(3):
            self.assertEqual(self.damage.attack_shields(self.attacker, self.hero, 150), 50)
        self.assertEqual(attribute(self.hero, 'shield'), 100)
        self.assertEqual(buff.shield_effects[0].attr_value, 100)
        self.assertEqual((self.hero.health, len(self.combat.events), len(self.core.timers)), before)

    def test_soldier_damage_spends_exactly_once(self):
        self.combat.enable_waves()
        event = next(e for e in self.combat.waves.events if e['faction'] == 2)
        soldier = self.combat.waves.create(event, 0)
        self.shield(1000)
        before = self.hero.health
        self.combat.wave_damage(soldier, self.hero, 100, soldier.atk_spell)
        expected = int(100 * 500 / (500 + self.hero.armor))
        self.assertEqual(attribute(self.hero, 'shield'), 1000 - expected)
        self.assertEqual(self.hero.health, before)

    def test_tower_addition_bypasses_shields_after_main(self):
        self.shield(1000)
        before = self.hero.health
        self.combat.apply_tower_damage(self.combat.towers.spells[24], self.hero, 150, shield_addition=50)
        self.assertEqual(attribute(self.hero, 'shield'), 900)
        self.assertEqual(self.hero.health, before - 50)

    def test_unsupported_creation_and_conditional_consumers_refuse_before_mutation(self):
        self.core.subscribe(self.kit, 'ON_BEFORE_MODIFY_ATTR', 'x', lambda **_: None)
        before = len(self.combat.events), self.combat.guids.next_guid
        with self.assertRaises(UnsupportedCombat):
            self.shield()
        self.assertEqual((len(self.combat.events), self.combat.guids.next_guid), before)
        self.core.unsubscribe(self.kit, 'ON_BEFORE_MODIFY_ATTR', 'x')
        buff = self.shield()
        buff.shield_effects[0].check_func = lambda *_: False
        before = self.hero.health, attribute(self.hero, 'shield')
        with self.assertRaises(UnsupportedCombat):
            self.hit(100)
        self.assertEqual((self.hero.health, attribute(self.hero, 'shield')), before)

    def test_shield_record_tracks_absorption(self):
        self.shield()
        self.kit.shield_record = {1: {999: [None, None, None, 0]}}
        self.hit(40)
        self.assertEqual(self.kit.shield_record[1][999][3], 40)

    def test_basic_attack_commits_shields_after_all_target_preflights(self):
        self.attacker.human = True
        self.hero.x, self.hero.z = self.attacker.x + 5, self.attacker.z
        self.hero.pos_snapshot.clear()
        self.hero.pos_snapshot.append((self.hero.x, self.hero.z))
        self.shield(1000)
        context = ActionContext(self.attacker, 100101, 1, True, False, cast_guid=991, hit_event='hit')
        cast = Cast(context, self.hero, 0, 0, 0, fired={'hit'})
        self.combat.attacks.casts[16] = cast
        other = self.combat.heroes[12]
        other.shield = 1
        with patch.object(self.combat.attacks, 'secondary_targets', return_value=[other]):
            before = self.hero.health, attribute(self.hero, 'shield'), len(self.combat.events)
            with self.assertRaises(UnsupportedCombat):
                self.combat.apply_physical_damage(cast)
            self.assertEqual((self.hero.health, attribute(self.hero, 'shield'), len(self.combat.events)), before)
        cast.hit_consumed = False
        other.shield = 0
        before = self.hero.health
        with patch.object(self.combat.attacks, 'secondary_targets', return_value=[]):
            self.combat.apply_physical_damage(cast)
        expected = self.damage.physical_attack(self.attacker, self.hero, self.attacker.attack_damage)
        self.assertEqual(attribute(self.hero, 'shield'), 1000 - expected)
        self.assertEqual(self.hero.health, before)

    def test_break_callback_deleting_another_exhausted_buff_is_safe(self):
        first = self.shield(20, buff_id=1001112)
        second = self.shield(30, buff_id=1001512)
        calls = []
        def broken(event_attacker, event_buff, event_effect):
            calls.append(event_buff.buff_id)
            self.core.del_buff(self.hero, first.buff_id)
        self.core.subscribe(self.kit, 'ON_SHIELD_BREAK', 'break', broken)
        self.hit(100)
        self.assertEqual(calls, [second.buff_id])
        self.assertTrue(first.is_released and second.is_released)
        self.assertEqual(attribute(self.hero, 'shield'), 0)

    def test_fatal_proxy_refusal_leaves_shields_unspent(self):
        self.shield(20)
        self.hero.fatal_proxy = True
        before = self.hero.health, attribute(self.hero, 'shield')
        with self.assertRaises(UnsupportedCombat):
            self.hit(self.hero.max_health * 2)
        self.assertEqual((self.hero.health, attribute(self.hero, 'shield')), before)

    def test_reserved_shield_survives_death_and_can_be_deleted_later(self):
        with patch.dict(kit_core.BUFFS[1001512], force_reserve_on_died=True):
            buff = self.shield()
            self.hero.is_dead = True
            self.core.died(11)
            self.assertIs(self.kit.buffs[buff.buff_id], buff)
            self.assertEqual(attribute(self.hero, 'shield'), 100)
            self.core.del_buff(self.hero, buff.buff_id)
            self.assertEqual(attribute(self.hero, 'shield'), 0)

    def test_creation_callbacks_share_ratios_in_source_order_before_attribute_add(self):
        calls = []
        def make(event_buff, event_target, event_caster, event_ratio_change_list):
            calls.append(('make', attribute(self.hero, 'shield')))
            self.assertIs(self.kit.buffs[event_buff.buff_id], event_buff)
            self.assertIs(event_target, self.hero)
            self.assertIs(event_caster, self.hero)
            event_ratio_change_list.append(.2)
        def take(event_buff, event_target, event_caster, event_ratio_change_list):
            calls.append(('take', list(event_ratio_change_list)))
            event_ratio_change_list.append(.3)
        self.core.subscribe(self.kit, 'ON_BEFORE_MAKE_SHEILD', 'make', make)
        self.core.subscribe(self.kit, 'ON_BEFORE_TAKE_SHIELD', 'take', take)
        self.shield()
        self.assertEqual(calls, [('make', 0), ('take', [.2])])
        self.assertEqual(attribute(self.hero, 'shield'), 150)

    def test_creation_callbacks_run_per_new_stack_but_not_refresh(self):
        calls = []
        self.core.subscribe(self.kit, 'ON_BEFORE_TAKE_SHIELD', 'take',
                            lambda **_: calls.append(attribute(self.hero, 'shield')))
        with patch.dict(kit_core.BUFFS[1001512], max_amount=3, shield=dict(type=1, base=100)):
            self.core.add_buff(self.hero, 1001512, None, 1000, amount=2)
            self.assertEqual(calls, [0, 100])
            self.core.modify_buff_amount(self.hero, 1001512, add_amount=1)
            self.assertEqual(calls, [0, 100, 200])
            self.core.add_buff(self.hero, 1001512, None, 1000)
            self.assertEqual(calls, [0, 100, 200])

    def test_creation_callback_exception_retains_source_preceding_buff_and_timer(self):
        def broken(**_):
            raise RuntimeError('shield callback failure')
        self.core.subscribe(self.kit, 'ON_BEFORE_TAKE_SHIELD', 'take', broken)
        with self.assertRaisesRegex(RuntimeError, 'shield callback failure'):
            self.shield()
        buff = self.kit.buffs[1001512]
        self.assertFalse(buff.shield_effects)
        self.assertEqual(attribute(self.hero, 'shield'), 0)
        self.assertIsNotNone(buff.timer)
        self.combat.tick = 1000
        self.core.advance(1000)
        self.assertTrue(buff.is_released)

    def test_creation_callback_deletion_refuses_without_orphan_effect(self):
        def deleted(event_buff, **_):
            self.core.del_buff(self.hero, event_buff.buff_id)
        self.core.subscribe(self.kit, 'ON_BEFORE_TAKE_SHIELD', 'take', deleted)
        with self.assertRaises(UnsupportedCombat):
            self.shield()
        self.assertFalse(self.kit.buffs)
        self.assertFalse(any(self.kit.shields.values()))
        self.assertEqual(attribute(self.hero, 'shield'), 0)

    def test_creation_callback_ratios_add_to_product_after_callback_attribute_change(self):
        self.core.attributes.modify(self.hero, 'heal_shield_enhance', 'val', .5)
        def take(event_ratio_change_list, **_):
            self.core.attributes.modify(self.hero, 'shield_enhance', 'val', 1)
            event_ratio_change_list.append(.5)
        self.core.subscribe(self.kit, 'ON_BEFORE_TAKE_SHIELD', 'take', take)
        self.shield()
        self.assertEqual(attribute(self.hero, 'shield'), 350)


if __name__ == '__main__':
    unittest.main()
