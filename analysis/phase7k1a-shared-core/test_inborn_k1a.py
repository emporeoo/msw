"""Source FastCastSpell/inborn, common_lv_up and Captain passive modules (7K-1A, pinned source)."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events, hit
from server.combat_gateway import kit_core, kit_inborn
from server.combat_gateway.combat_damage import SoldierState, UnsupportedCombat
import inborn_source_k1a as evidence


class InbornSource(unittest.TestCase):
    def test_source_record_and_runtime_data_reproduce_without_execution(self):
        value = evidence.derive()
        self.assertEqual(value, json.loads(evidence.TARGET.read_text()))
        self.assertEqual(value['runtime'], json.loads(evidence.PRODUCTION.read_text()))
        runtime = value['runtime']
        self.assertEqual(runtime['map']['common_spells'], [10000, 10013, 10018, 10039])
        self.assertEqual(runtime['heroes']['1001']['inborn'], [100151, 10013, 10018])
        # Map row 10018 (buff 100024) is this map's home_speed_refresh, not fixed id 10014.
        self.assertEqual(runtime['spells']['10018']['buff_id'], [100024])
        self.assertFalse(runtime['spells']['10039']['passive'])


class InbornBase(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.addCleanup(self.combat.close)
        self.core = self.combat.kits
        self.inborn = self.core.inborn
        self.hero = self.combat.heroes[11]
        self.kit = self.core.heroes[11]

    def advance(self, now):
        self.combat.tick = now
        self.core.advance(now)

    def state(self):
        return (self.combat.guids.next_guid, len(self.combat.events), {k: dict(v) for k, v in self.kit.hooks.items()},
                dict(self.hero.spell_detail), dict(self.inborn.spells), dict(self.kit.buffs))

    def level_to(self, level):
        while self.hero.level < level:
            self.hero.level += 1
            self.combat.economy.unit_level_up(self.hero)

    def published(self, event):
        seen = []
        self.core.event_subscribe(11, 'probe-' + event, event, 0, lambda cb, unit, args: seen.append(dict(args)))
        return seen


class Inborn(InbornBase):
    def test_captain_inborn_refuses_unported_home_refresh_before_any_state(self):
        before = self.state()
        with self.assertRaisesRegex(UnsupportedCombat, r'\[10018\]'):
            self.inborn.cast_inborn(11)
        self.assertEqual(self.state(), before)

    def test_learned_sequence_must_match_server_levelable_slots(self):
        self.hero.spell_lv_dict['splp'] = 0
        before = self.state()
        with self.assertRaisesRegex(UnsupportedCombat, 'levelability'):
            self.inborn.cast_inborn(11)
        self.assertEqual(self.state(), before)

    def test_ported_inborn_set_runs_in_learned_order_and_logs_ordinary_failures(self):
        rows = dict(kit_inborn.DATA['heroes']['1001'], inborn=[100151, 10013])
        rows['learned'] = [row for row in rows['learned'] if row[0] != 10018]
        order = []
        original = kit_inborn.KitInborn.fast_cast

        def record(inborn, spell, **kwargs):
            order.append(spell.spell_id)
            if spell.spell_id == 100151:
                raise RuntimeError('ordinary module failure')
            return original(inborn, spell, **kwargs)

        with patch.dict(kit_inborn.DATA['heroes'], {'1001': rows}), \
                patch.object(kit_inborn.KitInborn, 'fast_cast', record), \
                self.assertLogs('server.combat_gateway.kit_inborn', 'ERROR'):
            results = self.inborn.cast_inborn(11)
        self.assertEqual(order, [100151, 10013])
        self.assertEqual(results, {100151: None, 10013: True})
        self.assertIn('ON_UNIT_LV_UP', self.kit.hooks)

    def test_fast_cast_publishes_spell_end_records_statistics_and_sends_nothing(self):
        ends = self.published('ON_SPELL_END')
        spell = self.inborn.learned_spell(11, 10013)
        self.combat.tick = 250
        start = len(self.combat.events)
        self.assertTrue(self.inborn.fast_cast(spell))
        self.assertEqual(self.combat.events[start:], [])
        self.assertEqual(spell.start_cast_time, 250)
        self.assertEqual(list(self.kit.hooks['ON_UNIT_LV_UP']), [spell.guid])
        self.assertEqual([args['event_spell'] for args in ends], [spell])
        self.assertNotIn('break_type', ends[0])
        self.assertEqual(self.hero.spell_detail[10013], [1, 0, 0, {spell.guid}])
        self.assertIs(self.inborn.learned_spell(11, 10013), spell)

    def test_fast_cast_checks_death_global_forbid_and_cooldown_without_side_effects(self):
        spell = self.inborn.learned_spell(11, 10013)
        before = self.state()
        self.hero.is_dead = True
        self.assertFalse(self.inborn.fast_cast(spell))
        self.hero.is_dead = False
        self.kit.forbids[None] = {1}
        self.assertFalse(self.inborn.fast_cast(spell))
        del self.kit.forbids[None]
        self.kit.cooldowns[10013] = 1
        self.assertFalse(self.inborn.fast_cast(spell))
        del self.kit.cooldowns[10013]
        self.assertEqual(self.state(), before)

    def test_cannot_forbid_needs_no_tile_read_unless_the_outcome_depends_on_it(self):
        spell = self.inborn.learned_spell(11, 10013)
        self.kit.forbids['spl1'] = {1}
        self.assertFalse(self.core.casting.is_forbidden(11, spell))
        before = self.state()
        self.kit.forbids['10013'] = {2}
        with self.assertRaisesRegex(UnsupportedCombat, 'parent-tile'):
            self.inborn.fast_cast(spell)
        self.assertEqual(self.state()[1:], before[1:])
        del self.kit.forbids['10013']
        self.kit.forbids[10013] = {3}
        with self.assertRaisesRegex(UnsupportedCombat, 'parent-tile'):
            self.core.casting.is_forbidden(11, spell)
        with patch.dict(kit_core.SPELLS[10013], cannot_forbid2=True):
            self.assertFalse(self.core.casting.is_forbidden(11, spell))

    def test_xifu_learners_skip_level_up_subscription(self):
        rows = dict(kit_inborn.DATA['heroes']['1001'])
        rows['learned'] = rows['learned'] + [[10001, 'summoner10001', False]]
        with patch.dict(kit_inborn.DATA['heroes'], {'1001': rows}):
            self.assertTrue(self.inborn.fast_cast(self.inborn.learned_spell(11, 10013)))
        self.assertNotIn('ON_UNIT_LV_UP', self.kit.hooks)

    def test_active_or_unpinned_fast_cast_refuses(self):
        with self.assertRaises(UnsupportedCombat):
            self.inborn.learned_spell(11, 10018)
        spell = kit_core.Spell(10000, 'common10000', 1, caster_guid=11)
        with self.assertRaises(UnsupportedCombat):
            self.inborn.fast_cast(spell)


class LevelUp(InbornBase):
    def setUp(self):
        super().setUp()
        self.spell = self.inborn.learned_spell(11, 10013)
        self.assertTrue(self.inborn.fast_cast(self.spell))

    def test_level_up_adds_source_buff_and_damage_subscription(self):
        start = len(self.combat.events)
        self.level_to(2)
        buff = self.kit.buffs[100130]
        self.assertEqual((buff.caster, buff.spell, buff.spell_id), (11, self.spell, 10013))
        self.assertEqual(list(self.kit.hooks['ON_TAKE_DAMAGE']), [buff.guid])
        self.assertTrue(self.spell.custom['level_up_spell'])
        self.assertEqual(buff.on_del_callbackargs, (buff,))
        names = [name for name, _ in events(self.combat, start)]
        self.assertLess(names.index('NotifyUnitLevel'), names.index('NotifySpellLvState'))
        self.assertNotIn('NotifyUnitCure', names)

    def test_expiry_removes_damage_subscription_without_cure(self):
        self.level_to(2)
        self.hero.health -= 50
        before = self.hero.health
        buff = self.kit.buffs[100130]
        self.advance(1000)
        self.assertTrue(buff.is_released)
        self.assertNotIn('ON_TAKE_DAMAGE', self.kit.hooks)
        self.assertEqual(self.hero.health, before)

    def test_above_limit_and_force_upgrade_add_nothing(self):
        self.level_to(6)
        self.core.del_buff(self.hero, 100130)
        self.hero.force_upgrade = True
        self.core.publish(11, 'ON_UNIT_LV_UP')
        self.assertNotIn(100130, self.kit.buffs)
        del self.hero.force_upgrade
        self.core.publish(11, 'ON_UNIT_LV_UP')
        self.assertIn(100130, self.kit.buffs)
        self.core.del_buff(self.hero, 100130)
        self.level_to(7)
        self.assertNotIn(100130, self.kit.buffs)
        self.assertNotIn('ON_TAKE_DAMAGE', self.kit.hooks)

    def test_hero_hit_deletes_buff_and_soldier_hit_keeps_it(self):
        self.level_to(2)
        buff = self.kit.buffs[100130]
        soldier = SoldierState(9001, 2, 0, 0, 0)
        # Synthetic observer publication: no soldier-to-hero producer runs in this fixture.
        self.core.publish(11, 'ON_TAKE_DAMAGE', event_caster=soldier, event_target=self.hero)
        self.assertIs(self.kit.buffs.get(100130), buff)
        hit(self.combat, 16, 11, 10)
        self.assertTrue(buff.is_released)
        self.assertNotIn(100130, self.kit.buffs)
        self.assertNotIn('ON_TAKE_DAMAGE', self.kit.hooks)


class CaptainPassive(InbornBase):
    def setUp(self):
        super().setUp()
        self.spell = self.inborn.learned_spell(11, 100151)
        self.assertTrue(self.inborn.fast_cast(self.spell))
        self.shield = self.inborn.shield
        self.go, self.back = (kit_inborn.SHIELD['EVENT_ON_SHIELD_GO'], kit_inborn.SHIELD['EVENT_ON_SHIELD_BACK'])

    def test_start_and_clear_manage_custom_string_subscriptions(self):
        self.assertEqual(list(self.kit.hooks[self.go]), [self.spell.guid])
        self.assertEqual(list(self.kit.hooks[self.back]), [self.spell.guid])
        self.inborn.clear(11, 100151)
        self.assertNotIn(self.go, self.kit.hooks)
        self.assertNotIn(self.back, self.kit.hooks)

    def test_shield_back_adds_level_ranged_shield_buff_and_weapon_notify(self):
        for level, buff_id in ((1, 1001112), (5, 1001112), (6, 1001113), (11, 1001114), (16, 1001115)):
            self.level_to(level)
            visible = self.published('ON_SET_WEAPON_VISIBLE')
            start = len(self.combat.events)
            self.shield.SetHasShield(self.hero, True)
            self.assertIn(buff_id, self.kit.buffs)
            self.assertEqual(visible[-1]['event_weapon_id'], 0)
            self.assertIs(visible[-1]['event_visible'], True)
            name, frame = events(self.combat, start)[0]
            self.assertEqual(name, 'NotifySetWeaponVisible')
            self.assertEqual(frame[1:3], [0, True])
            self.assertTrue(self.shield.HasShield(self.hero))
            self.core.del_buff(self.hero, buff_id)
            self.core.event_unsubscribe(11, 'ON_SET_WEAPON_VISIBLE', 'probe-ON_SET_WEAPON_VISIBLE')

    def test_shield_back_powers_learned_spl2_and_switch_back_clears_it(self):
        self.assertTrue(self.core.learn(11, 'spl2'))
        start = len(self.combat.events)
        self.shield.SetHasShield(self.hero, True)
        self.assertEqual(self.kit.slots['spl2'], 100161)
        powered = [(args, self.combat.event_recipients.get(start + i)) for i, (name, args) in
                   enumerate(events(self.combat, start)) if name == 'NotifyUISpellPowered']
        self.assertEqual(powered, [(['spl2', True, 7, False, 130], 11)])
        key = kit_inborn.PASSIVE['EVENT_ID_SPL2']
        self.assertIn(key, self.kit.hooks['ON_SWITCH_SPELL'])
        self.assertEqual(self.inborn.slot_power[11]['spl2'], (True, 7, False))
        start = len(self.combat.events)
        self.core.switching.cancel(11, 'spl2')
        self.assertEqual(self.kit.slots['spl2'], 100121)
        powered = [args for name, args in events(self.combat, start) if name == 'NotifyUISpellPowered']
        self.assertEqual(powered, [['spl2', False, 7, False, 130]])
        self.assertNotIn('ON_SWITCH_SPELL', self.kit.hooks)

    def test_shield_back_without_spl2_only_adds_shield(self):
        start = len(self.combat.events)
        self.shield.SetHasShield(self.hero, True)
        self.assertEqual([name for name, _ in events(self.combat, start)], ['NotifySetWeaponVisible', 'NotifyAddBuff'])
        self.assertNotIn('ON_SWITCH_SPELL', self.kit.hooks)

    def test_shield_go_refuses_before_weapon_state_for_unported_atk1_switch(self):
        before = self.state(), self.shield.HasShield(self.hero)
        with self.assertRaisesRegex(UnsupportedCombat, 'atk1 switching'):
            self.shield.SetHasShield(self.hero, False)
        self.assertEqual((self.state(), self.shield.HasShield(self.hero)), before)


class CastStatistics(InbornBase):
    def test_start_cast_records_statistic_after_start(self):
        self.assertEqual(self.core.command(11, 'common10000', None), 'started')
        spell = self.kit.cur_spell
        self.assertEqual(self.hero.spell_detail[10000], [1, 0, 0, {spell.guid}])

    def test_close_clears_inborn_state(self):
        self.inborn.fast_cast(self.inborn.learned_spell(11, 10013))
        self.inborn.slot_power[11] = {'spl2': (True, 7, False)}
        self.combat.close()
        self.assertEqual((self.inborn.spells, self.inborn.slot_power, self.inborn.shield.weapon_status), ({}, {}, {}))


if __name__ == '__main__':
    unittest.main()
