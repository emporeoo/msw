"""Hand-arithmetic modifier and source buff-consumer checks; no recovered code executed."""
from pathlib import Path
from copy import deepcopy
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match, events
from server.combat_gateway.kit_attributes import KitAttrMod
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.combat_damage import UnsupportedCombat


class ModifierArithmetic(unittest.TestCase):
    def test_order_negative_reduction_extra_org_clamps_and_ratio(self):
        model = KitAttrMod(org=100)
        for kind, value in [('val', 30), ('val', -20), ('pct', .5), ('pct', -.2),
                            ('negative_reduce', .25), ('pctr', .2), ('pctr', .1),
                            ('pct_extra', .3), ('pct_org', .1), ('min', 30), ('max', 150), ('ratio', .5)]:
            self.assertTrue(model.update(kind, value))
        expected = (100 + 30 - 20 * .75) * (1 + .5 - .2 * .75)
        expected *= 1 - (1 - .8 * .9) * .75
        expected += (expected - 100) * .3
        expected += 100 * .1
        expected = min(150, max(30, expected)) * 1.5
        self.assertAlmostEqual(model.result, expected)

    def test_keyed_reductions_accumulate_then_remove(self):
        model = KitAttrMod(org=1)
        for value in (.2, .1):
            model.update('pctr', value, key=9)
        model.update('pctr', .2, key=10)
        self.assertAlmostEqual(model.result, .7 * .8)
        model.update('pctr', .3, False, key=9)
        self.assertEqual(model.keyed, {10: .2})
        self.assertAlmostEqual(model.result, .8)
        model.update('pctr', .2, False, key=10)
        self.assertEqual(model.result, 1)

    def test_mutex_strongest_replaces_and_restores(self):
        model = KitAttrMod(org=1)
        model.update('pctr', .2, mutex='slow', key=1)
        model.update('pctr', .4, mutex='slow', key=2)
        self.assertAlmostEqual(model.result, .6)
        model.update('pctr', .4, False, mutex='slow', key=2)
        self.assertAlmostEqual(model.result, .8)
        model.update('pctr', .2, False, mutex='slow', key=1)
        self.assertEqual(model.result, 1)

    def test_source_min_max_extremes_and_first_lock(self):
        model = KitAttrMod(org=100)
        for kind, value in [('max', 60), ('max', 80), ('min', 20), ('min', 40)]:
            model.update(kind, value)
        self.assertEqual(model.result, 80)
        model.update('lock', 0)
        model.update('lock', 7)
        self.assertEqual(model.result, 0)
        model.update('lock', 0, False)
        self.assertEqual(model.result, 7)
        model.update('lock', 7, False)
        self.assertEqual(model.result, 80)
        self.assertEqual(model.notify_data(), (100000, 80000))


class AttributeConsumers(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = match()
        self.core = self.combat.kits
        self.hero = self.combat.heroes[11]

    def tearDown(self):
        self.combat.close()

    def test_max_health_increase_decrease_and_equipment_ratio(self):
        attrs = self.core.attributes
        maximum = self.hero.max_health
        self.hero.health = maximum / 2
        attrs.modify(self.hero, 'max_health', 'val', 100)
        self.assertEqual(self.hero.health, maximum / 2 + 100)
        attrs.modify(self.hero, 'max_health', 'val', 100, is_add=False)
        self.assertEqual(self.hero.max_health, maximum)
        self.hero.health = maximum / 2
        attrs.modify(self.hero, 'max_health', 'val', maximum, equip=True)
        self.assertEqual(self.hero.health, maximum)
        self.assertTrue(self.hero.attributes.matches(self.hero))

    def test_cooldown_cap_retimes_existing_cooldown_and_notifies(self):
        self.core.learn(11, 'spl2')
        self.core.start_cooldown(11, 100121, notify=False)
        self.combat.tick = 2000
        start = len(self.combat.events)
        self.core.attributes.modify(self.hero, 'cd_reduce', 'val', .5)
        self.assertEqual(self.hero.attributes.effective('cd_reduce'), .4)
        self.assertEqual(self.core.heroes[11].cooldowns[100121] - self.combat.tick, 2400)
        self.assertEqual([name for name, _ in events(self.combat, start)],
                         ['NotifyUISpellCooldown', 'NotifySpellReduceCooldown'])
        self.combat.economy.flush_mods()
        self.assertEqual(events(self.combat)[-1][0], 'NotifyCombineUnitMod')
        self.assertIn([36, [0, 400]], events(self.combat)[-1][1][0][0][1])

    def test_buff_reduction_stacks_and_expires_with_damage_consumer(self):
        spell = kit_core.Spell(100121, 'spl2', self.combat.guids.allocate())
        damage = kit_damage.KitDamage(self.core)
        self.core.add_buff(self.hero, 100161, spell, 1000)
        self.core.add_buff(self.hero, 100162, spell, 2000)
        self.assertAlmostEqual(kit_damage.attribute(self.hero, 'damage_reduce'), .64)
        attacker = self.combat.heroes[16]
        before = self.hero.health
        made, _ = damage.deal_damage(dict(type=1, base=100), attacker, spell, [self.hero])
        armor = self.hero.attributes.effective('phy_armor')
        self.assertEqual(made, int(64 * (1 - armor / (500 + armor))))
        self.assertEqual(self.hero.health, before - made)
        self.combat.tick = 1000
        self.core.advance(1000)
        self.assertAlmostEqual(kit_damage.attribute(self.hero, 'damage_reduce'), .8)
        self.combat.tick = 2000
        self.core.advance(2000)
        self.assertEqual(kit_damage.attribute(self.hero, 'damage_reduce'), 1)
        self.assertEqual(self.core.heroes[11].buffs, {})

    def test_unsupported_speed_buff_refused_before_guid_state_or_events(self):
        spell = kit_core.Spell(100121, 'spl2', 999)
        before = self.combat.guids.next_guid, len(self.combat.events), self.hero.attributes.effective('speed')
        with self.assertRaises(UnsupportedCombat):
            self.core.add_buff(self.hero, 100114, spell, 1000)
        self.assertEqual((self.combat.guids.next_guid, len(self.combat.events), self.hero.attributes.effective('speed')), before)
        self.assertEqual(self.core.heroes[11].buffs, {})

    def test_attribute_before_hook_replacement_and_after_source_branch(self):
        kit = self.core.heroes[11]
        called = []
        def replace(attr_list, **_):
            attr_list.append(dict(attr_name='abt_power', attr_value=30, field_name='val', is_add=True))
        self.core.subscribe(kit, 'ON_BEFORE_MODIFY_ATTR', 'replace', replace)
        self.core.subscribe(kit, 'ON_AFTER_MODIFY_ATTR', 'after', lambda **_: called.append(True))
        before = self.hero.attack_damage
        self.core.attributes.modify(self.hero, 'atk_damage', 'val', 10)
        self.assertEqual(self.hero.attack_damage, before)
        self.assertEqual(self.hero.attributes.effective('abt_power'), 30)
        self.assertEqual(called, [])

    def test_death_removes_ordinary_buff_and_timer_but_preserves_reserved(self):
        ordinary = self.core.add_buff(self.hero, 100161, None, 1000)
        with patch.dict(kit_core.BUFFS[100162], force_reserve_on_died=True):
            reserved = self.core.add_buff(self.hero, 100162, None, 2000)
            self.core.died(11)
            self.assertEqual(self.core.heroes[11].buffs, {100162: reserved})
            self.assertAlmostEqual(self.hero.attributes.effective('damage_reduce'), .8)
            self.assertNotIn(ordinary.timer, [row[1] for row in self.core.timers])
            self.combat.tick = 2000
            self.core.advance(2000)
            self.assertEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_late_hook_subscription_refused_and_removal_preflight_preserves_state(self):
        buff = self.core.add_buff(self.hero, 100161, None, 1000)
        kit = self.core.heroes[11]
        with self.assertRaises(UnsupportedCombat):
            self.core.subscribe(kit, 'ON_BEFORE_MODIFY_ATTR', 'late', lambda **_: None)
        self.assertFalse(kit.hooks.get('ON_BEFORE_MODIFY_ATTR'))
        kit.hooks['ON_BEFORE_MODIFY_ATTR'] = {'injected': lambda **_: self.fail('must not run')}
        before = deepcopy(self.hero.attributes.mods), len(self.combat.events), list(self.core.timers)
        with self.assertRaises(UnsupportedCombat):
            self.core.del_buff(self.hero, 100161)
        self.assertIs(kit.buffs[100161], buff)
        self.assertEqual((self.hero.attributes.mods, len(self.combat.events), self.core.timers), before)
        kit.hooks.clear()
        self.core.del_buff(self.hero, 100161)
        self.assertEqual(self.hero.attributes.effective('damage_reduce'), 1)

    def test_multi_attribute_refusal_is_before_first_change(self):
        proto = deepcopy(kit_core.BUFFS[100161])
        proto['attr'] += kit_core.BUFFS[100114]['attr']
        with patch.dict(kit_core.BUFFS, {100161: proto}):
            before = deepcopy(self.hero.attributes.mods), self.combat.guids.next_guid, len(self.combat.events)
            with self.assertRaises(UnsupportedCombat):
                self.core.add_buff(self.hero, 100161, None, 1000)
            self.assertEqual((self.hero.attributes.mods, self.combat.guids.next_guid, len(self.combat.events)), before)
            self.assertEqual(self.core.heroes[11].buffs, {})

    def test_cooldown_retiming_without_spell_reduction_eligibility(self):
        self.core.learn(11, 'spl2')
        with patch.dict(kit_core.SPELLS[100121], can_cd_reduce=False):
            self.core.start_cooldown(11, 100121, notify=False)
            self.combat.tick = 2000
            self.core.attributes.modify(self.hero, 'cd_reduce', 'val', .2)
            self.assertEqual(self.core.max_cooldown(11, 100121), 6000)
            self.assertEqual(self.core.heroes[11].cooldowns[100121] - self.combat.tick, 3200)

    def test_zero_attack_speed_buff_refused_before_commit(self):
        self.combat.attacks.cooldowns[11] = 1000
        proto = deepcopy(kit_core.BUFFS[100161])
        proto['attr'] = [{'id': 1084, 'value': 0}]
        before = (deepcopy(self.hero.attributes.mods), self.hero.attack_speed,
                  self.combat.guids.next_guid, len(self.combat.events), list(self.core.timers))
        with patch.dict(kit_core.BUFFS, {100161: proto}):
            with self.assertRaises(UnsupportedCombat):
                self.core.add_buff(self.hero, 100161, None, 1000)
        self.assertEqual((self.hero.attributes.mods, self.hero.attack_speed,
                          self.combat.guids.next_guid, len(self.combat.events), self.core.timers), before)
        self.assertEqual(self.core.heroes[11].buffs, {})


if __name__ == '__main__':
    unittest.main()
