"""Source-shaped spell hits through real wave and structure lifecycle owners."""
from copy import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import load, ROOT, events
from server.combat_gateway.combat_damage import UnsupportedCombat, SoldierState
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.hero_attributes import AttrMod

fixture = load('nonhero_continuous_fixture', ROOT / 'analysis/phase7j2-continuous-waves/fixture.py')


class NonheroDamage(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = fixture.full_match()
        self.combat.enable_kits(seed=17)
        self.damage = KitDamage(self.combat.kits)
        self.hero = self.combat.heroes[11]
        self.spell = Spell(100121, 'spl2', self.combat.guids.allocate())

    def tearDown(self):
        self.combat.close()

    def soldier(self, faction=2, level=0):
        waves = self.combat.waves
        waves.push_due(8000)
        event = next(event for queue in waves.queues for event in queue if event['faction'] == faction)
        if waves.scheduler is not None:
            waves.scheduler.level = level
        return waves.create(event, 8000)

    def hit(self, target, kind=2, base=1000, **values):
        return self.damage.deal_damage(dict(type=kind, base=base, **values), self.hero,
                                       self.spell, [target])

    def test_soldier_category_limits_and_ratio_do_not_apply_hero_caps(self):
        soldier = self.soldier()
        before = soldier.health
        made, origin = self.hit(soldier, kind=3, base=1000, max=400, max_soldier=100,
                                max_hero=1, soldier_damage_ratio=.5)
        self.assertEqual((made, origin, before - soldier.health), (50, 50, 50))
        self.assertNotIn(soldier.guid, self.hero.make_damage_detail)
        self.assertEqual(self.hero.make_damage_detail['T4'], 50)
        self.assertEqual(self.hero.spell_detail[self.spell.spell_id][2], 50)

    def test_continuous_soldier_magic_resistance_and_armour_are_consumed(self):
        soldier = self.soldier(level=30)
        row = self.combat.waves.data['units'][str(soldier.unit_id)]['levels'][30]['attrs']
        for kind, name in ((1, 'phy_armor'), (2, 'mgc_resist')):
            with self.subTest(kind=kind):
                soldier.health = soldier.max_health
                expected = int(100 * 500 / (500 + row[name]))
                made, _ = self.hit(soldier, kind=kind, base=100)
                self.assertEqual(soldier.max_health - soldier.health, expected)
                self.assertEqual(made, expected)

    def test_soldier_type_immunity_and_invalid_identity(self):
        soldier = self.soldier()
        for kind, flag in ((1, 'immune_physical'), (2, 'immune_magic'), (3, 'immune_true_damage')):
            setattr(soldier, flag, True)
            before = soldier.health, self.hero.damage_made, len(self.combat.events)
            self.assertEqual(self.hit(soldier, kind=kind), (0, 0))
            self.assertEqual((soldier.health, self.hero.damage_made, len(self.combat.events)), before)
            setattr(soldier, flag, False)
        for invalid in (copy(soldier), SoldierState(123456, 2, 0, 0, 0, unit_type=3)):
            with self.assertRaises(UnsupportedCombat):
                self.hit(invalid)

    def test_lethal_duplicate_targets_settle_once_and_remove_movement(self):
        soldier = self.soldier()
        before = self.hero.gold
        self.damage.deal_damage(dict(type=3, base=100000), self.hero, self.spell,
                                [soldier, soldier])
        self.combat._flush_damage()
        self.combat._drain_deaths()
        self.assertTrue(soldier.is_dead)
        self.assertNotIn(soldier.guid, self.combat.mapper_units)
        self.assertNotIn(soldier.guid, self.combat.soldier_ai.states)
        self.assertEqual(self.hero.kill_soldier_cnt, 1)
        gold = self.hero.gold
        self.assertGreater(gold, before)
        self.hit(soldier, kind=3, base=100000)
        self.combat._drain_deaths()
        self.assertEqual(self.hero.gold, gold)
        self.assertEqual(len([d for d in self.combat.deaths if d['victim'] == soldier.guid]), 1)

    def test_source_direct_kill_threshold_applies_to_a_spell(self):
        soldier = self.soldier()
        soldier.health = soldier.max_health * .19
        made, _ = self.hit(soldier, kind=3, base=1)
        self.assertEqual(made, soldier.max_health * .19)
        self.combat._drain_deaths()
        self.assertTrue(soldier.is_dead)

    def test_reward_refusal_precedes_health_and_rng(self):
        soldier = self.soldier()
        self.hero.support_equipment = True
        before = soldier.health, self.combat.kits.random.draws, self.hero.gold
        with self.assertRaises(UnsupportedCombat):
            self.hit(soldier, base=100000, can_crit=True)
        self.assertEqual((soldier.health, self.combat.kits.random.draws, self.hero.gold), before)

    def test_tower_ratio_extra_defence_guard_and_no_critical_or_vamp(self):
        target = self.combat.towers.target(24)
        self.hero.attributes.mods['all_vamp'] = AttrMod(val=.5)
        self.hero.health -= 1000
        before = self.hero.health, target.health, self.combat.kits.random.draws
        defence = self.combat.towers.damage_reduce(24, self.combat.tick)
        guard = self.combat.towers.guard_town_reduction(24, self.hero)
        made, origin = self.damage.deal_damage(dict(type=2, base=1000, can_crit=True),
            self.hero, self.spell, [target], extra=100, force_crit=True)
        raw = int(550 * defence * 500 / 700)
        expected = raw - raw * guard
        self.assertEqual(made, expected)
        self.assertEqual(origin, 550)
        self.assertEqual(target.health, before[1] - expected)
        self.assertEqual((self.hero.health, self.combat.kits.random.draws), (before[0], before[2]))
        self.assertIs(self.combat.damage_batch[-1][5], False)

    def test_tower_true_damage_defence_keeps_source_minimum_one(self):
        target = self.combat.towers.target(24)
        state = self.combat.towers.spells[24]
        state.hero_enemy_set[self.hero.guid] = True
        self.assertFalse(state.weak_defense_attr)
        before = target.health
        self.assertEqual(self.hit(target, kind=3, base=1000)[0], 1)
        self.assertEqual(before - target.health, 1)
        state.soldier_enemy_set[999] = True
        self.combat.towers._soldier_defense_state(state)
        self.assertEqual(self.hit(target, kind=3, base=1000)[0], 500)

    def test_protected_friendly_and_forged_buildings_refuse(self):
        for target in (self.combat.towers.target(25), self.combat.towers.target(23),
                       copy(self.combat.towers.target(24)), self.combat.towers.target(34)):
            with self.subTest(guid=target.guid):
                before = target.health, len(self.combat.events), self.hero.gold
                with self.assertRaises(UnsupportedCombat):
                    self.hit(target, base=10000000)
                self.assertEqual((target.health, len(self.combat.events), self.hero.gold), before)

    def test_building_statistics_use_hp_removed_and_once_only_rewards(self):
        target = self.combat.towers.target(24)
        original = target.health
        self.combat.tick = 1234
        made, _ = self.hit(target, base=100000000)
        self.assertGreater(made, original)
        self.assertTrue(target.is_dead)
        self.assertEqual(target.take_total_damage, original)
        self.assertEqual(target.take_damage_detail, {11: original})
        self.assertEqual(target.be_attacked, {11: 1234})
        self.assertEqual(target.take_damage_recent[-1], (1234, 11, self.spell.spell_id, 2, original))
        self.assertEqual(self.hero.make_building_total_damage, original)
        self.assertEqual(self.hero.make_damage_detail['T6'], original)
        self.assertEqual(self.hero.destroy_building_count, 1)
        gold = self.hero.gold
        self.combat._drain_deaths()
        self.hit(target, base=100000000)
        self.assertEqual((self.hero.gold, self.hero.destroy_building_count), (gold, 1))
        self.assertFalse(self.combat.towers._pre_die_list(25))

    def test_base_destruction_uses_structure_chain_and_match_end(self):
        for guid in (24, 25, 26):
            self.hit(self.combat.towers.target(guid), base=100000000)
        target = self.combat.towers.target(34)
        self.assertFalse(self.combat.towers._pre_die_list(34))
        self.hit(target, base=100000000)
        self.assertTrue(target.is_dead)
        self.assertTrue(self.combat.game_over)

    def test_first_wave_soldier_uses_its_existing_reward_owner(self):
        self.combat.close()
        self.combat, self.runtime = fixture.full_match(schedule='first')
        self.combat.enable_kits()
        self.damage = KitDamage(self.combat.kits)
        self.hero = self.combat.heroes[11]
        soldier = self.soldier()
        made, _ = self.hit(soldier, kind=2, base=100)
        self.assertEqual(made, 100)
        self.hit(soldier, kind=3, base=100000)
        self.combat._drain_deaths()
        self.assertEqual(self.hero.kill_soldier_cnt, 1)
        self.assertTrue(soldier.is_dead)

    def test_two_soldiers_in_one_action_have_separate_death_rewards(self):
        first, second = self.soldier(), self.soldier()
        self.damage.deal_damage(dict(type=3, base=100000), self.hero, self.spell, [first, second])
        self.combat._drain_deaths()
        self.assertEqual(self.hero.kill_soldier_cnt, 2)
        self.assertTrue(first.is_dead and second.is_dead)
        self.assertEqual({d['victim'] for d in self.combat.deaths}, {first.guid, second.guid})

    def test_building_spell_assist_is_retained_for_destruction_settlement(self):
        target = self.combat.towers.target(24)
        assistant = self.combat.heroes[12]
        spell = Spell(100121, 'spl2', self.combat.guids.allocate())
        self.damage.deal_damage(dict(type=2, base=1000), assistant, spell, [target])
        self.hit(target, base=100000000)
        self.assertEqual((assistant.assist_building_count, self.hero.destroy_building_count), (1, 1))
        self.assertIn(assistant.guid, target.be_attacked)

    def test_tower_category_limits_and_health_bonus_exemption(self):
        target = self.combat.towers.target(24)
        self.combat.towers.spells[24].hero_enemy_set[11] = True
        made, origin = self.hit(target, base=1000, min_building=200, max_building=250,
                                max_hero=1, turret_damage_ratio=.5,
                                target_bonus=[dict(source=-50, power=1)])
        self.assertEqual(origin, 250)
        self.assertGreater(made, 1)

    def test_correct_spell_context_and_source_fingerprints(self):
        target = self.combat.towers.target(24)
        self.hit(target)
        context = self.combat.contexts[self.spell.guid]
        self.assertEqual((context.spell_type, context.is_normal_attack, context.is_passive), (2, False, False))
        import nonhero_source_preflight as source
        import json
        self.assertEqual(source.derive(), json.loads((Path(__file__).parent / 'nonhero_source_preflight.json').read_text()))

    def test_real_spl2_row_consumes_soldier_max_health_bonus(self):
        from server.combat_gateway.kit_core import SPELLS
        for schedule in ('first', 'continuous'):
            with self.subTest(schedule=schedule):
                self.combat.close()
                self.combat, self.runtime = fixture.full_match(schedule=schedule)
                self.combat.enable_kits()
                self.damage = KitDamage(self.combat.kits)
                self.hero = self.combat.heroes[11]
                soldier = self.soldier()
                base = 50 + self.hero.attack_damage * .45 + soldier.max_health * .04
                made, origin = self.damage.deal_damage(SPELLS[100121]['damage'][0], self.hero,
                                                       self.spell, [soldier])
                self.assertAlmostEqual(origin, base)
                self.assertEqual(made, int(base * 500 / (500 + soldier.armor)))


if __name__ == '__main__':
    unittest.main()
