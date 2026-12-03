"""Source damage/cure statistics bookkeeping (statisticMakeCure/TakeCure/MakeDamage/TakeDamage).

Pinned source: ``gcore/components/statistic_comp.py`` (``statisticMakeDamage`` :305,
``statisticTakeDamage`` :331, ``statisticMakeCure`` :356, ``statisticTakeCure`` :369);
``gcore/systems/cure_system.py`` :38/:64. Only the stat counters and the support/
recent-damage maps are ported. The ``e_cure`` achievement bookkeeping needs
``HeroAchievementParametersProto`` and ``statisticECureAdd/Update`` and stays unported.
"""
import json
from collections import deque
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import test_final_damage_impl2 as final
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage


class CureStatistics(unittest.TestCase):
    def setUp(self):
        self.combat = final.combat_for([1001, 1001])
        self.addCleanup(self.combat.close)
        self.core = self.combat.enable_kits(seed=0)
        self.caster, self.target = self.combat.heroes[11], self.combat.heroes[12]
        self.spell = Spell(100121, 'spl2', 1000, caster_guid=11)
        self.damage = KitDamage(self.core)
        self.caster.health -= 400
        self.target.health -= 400

    def cure(self, targets, **proto):
        return self.damage.deal_cure(dict(type=5, base=100, **proto), self.caster,
                                     self.spell, targets)

    def test_hero_target_cure_updates_all_three_source_totals(self):
        made, origin = self.cure([self.target])
        self.assertEqual((made, origin), (100, 100))
        self.assertEqual(self.caster.make_total_cure, 100)
        self.assertEqual(self.caster.make_hero_total_cure, 100)
        self.assertEqual(self.caster.make_cure_detail, {100121: 100})
        self.assertEqual(self.caster.improve_detail, {1: 1, 2: 0, 3: 0})

    def test_nonhero_branch_counts_cure_improve_but_not_hero_total(self):
        # ``deal_cure`` refuses a non-hero target (``_hero``), so the source CURE-vs-
        # HERO_CURE split is exercised at the ported statistic function itself. Source
        # reads only ``target.is_hero`` here, which the port represents as ``unit_type``.
        soldier = type('Soldier', (), dict(unit_type=4))()
        self.damage._make_cure(self.caster, soldier, self.spell, 40)
        self.assertEqual(self.caster.make_total_cure, 40)
        self.assertEqual(self.caster.make_hero_total_cure, 0)
        self.assertEqual(self.caster.make_cure_detail, {100121: 40})
        self.assertEqual(self.caster.improve_detail, {1: 0, 2: 1, 3: 0})

    def test_cure_detail_accumulates_per_spell_id(self):
        self.cure([self.target])
        self.cure([self.caster])
        self.assertEqual(self.caster.make_total_cure, 200)
        self.assertEqual(self.caster.make_cure_detail, {100121: 200})
        self.assertEqual(self.caster.make_hero_total_cure, 200)
        self.assertEqual(self.caster.improve_detail[1], 2)

    def test_take_cure_records_support_recency_without_e_cure_achievement(self):
        self.cure([self.target])
        self.assertEqual(self.target.be_supported_dict, {11: self.combat.tick})
        # The achievement record is deliberately unported, not silently zeroed.
        self.assertFalse(hasattr(self.target, 'e_cure_record'))

    def test_mana_cure_counts_a_spell_hit_and_leaves_make_cure_totals_alone(self):
        self.caster.mana = 0
        self.core.statistic_cast(self.caster, self.spell)
        made, _ = self.damage.deal_cure(dict(type=6, base=50), self.caster, self.spell,
                                        [self.caster])
        self.assertEqual(made, 50)
        self.assertEqual(self.caster.spell_detail[100121][1], 1)
        self.assertEqual((self.caster.make_total_cure, self.caster.make_hero_total_cure), (0, 0))
        self.assertEqual(self.caster.improve_detail, {1: 0, 2: 0, 3: 0})

    def test_unported_and_dead_targets_leave_statistics_untouched(self):
        self.assertEqual(self.cure([]), (0, 0))
        self.target.is_dead = True
        self.assertEqual(self.cure([self.target]), (0, 100))
        self.assertEqual((self.caster.make_total_cure, self.caster.make_hero_total_cure), (0, 0))
        self.assertEqual(self.caster.improve_detail, {1: 0, 2: 0, 3: 0})

    def test_statistics_are_json_serializable_in_the_combat_snapshot(self):
        self.cure([self.target])
        value = json.loads(json.dumps(self.combat.snapshot()))
        row = next(h for h in value['heroes'] if h['guid'] == 11)
        self.assertEqual(row['make_total_cure'], 100)
        self.assertEqual(row['make_hero_total_cure'], 100)
        self.assertEqual(row['make_cure_detail'], {'100121': 100})
        self.assertEqual(row['improve_detail'], {'1': 1, '2': 0, '3': 0})


class BuffStatistics(unittest.TestCase):
    """``statistic_comp.statisticMakeBuff``/``statisticShieldAdd`` at ``buff_system.py:174``."""

    def setUp(self):
        # The roster fixture registers both heroes in the kit engine, which
        # ``add_buff`` requires; the tower fixture does not.
        self.combat = final.combat_for([1001, 1001])
        self.addCleanup(self.combat.close)
        self.core = self.combat.enable_kits(seed=0)
        self.caster, self.target = self.combat.heroes[11], self.combat.heroes[12]
        self.spell = Spell(100121, 'spl2', 1000, caster_guid=11)

    def test_debuff_buff_increments_the_caster_add_buff_counter(self):
        # 1011064 is a real supported debuff row (silence effect, no attr/shield).
        self.core.add_buff(self.target, 1011064, self.spell, 1000)
        self.assertEqual(self.caster.improve_detail, {1: 0, 2: 0, 3: 1})

    def test_speed_down_debuff_records_control_time_on_the_caster(self):
        # 1001116 is the one available row with an explicit negative ``speed`` attr;
        # its control effect row is unported, so the speed-down accounting is exercised
        # through the same function the add path calls.
        from server.combat_gateway import kit_core
        proto = kit_core.BUFFS[1001116]
        buff = type('Buff', (), dict(max_duration=1500))()
        self.core._statistic_make_buff(self.caster, self.target, buff, proto, self.spell)
        self.assertEqual(self.caster.control_time_detail['speed_down'], 1500)
        self.assertEqual(self.caster.improve_detail[3], 1)

    def test_non_debuff_buff_records_no_improve_counter(self):
        # A non-debuff row with no speed attr leaves both counters untouched.
        from server.combat_gateway import kit_core
        proto = kit_core.BUFFS[1001512]
        buff = type('Buff', (), dict(max_duration=1000, shield_effects=[]))()
        self.core._statistic_make_buff(self.caster, self.target, buff, proto, self.spell)
        self.assertEqual(self.caster.improve_detail, {1: 0, 2: 0, 3: 0})
        self.assertEqual(self.caster.control_time_detail.get('speed_down'), None)

    def test_shield_add_records_the_caster_on_the_target_kit(self):
        buff = self.core.add_buff(self.target, 1001512, self.spell, 3000)
        record = self.core.heroes[12].shield_record
        self.assertEqual(list(record), [1])
        guid, info = next(iter(record[1].items()))
        self.assertEqual(guid, buff.guid)
        self.assertEqual((info[0], info[2], info[3], info[4]),
                         (self.combat.tick, self.caster, 0, self.spell))
        self.assertGreater(info[1], 0)
        # ``info[1]`` is the first shield effect's value, per source.
        self.assertEqual(info[1], buff.shield_effects[0].attr_value)
        self.assertIs(self.core.heroes[12].buffs[1001512], buff)

    def test_self_shield_is_not_recorded(self):
        self.core.add_buff(self.caster, 1001512, self.spell, 3000)
        self.assertEqual(self.core.heroes[11].shield_record, {})

    def test_enemy_debuff_records_the_caster_in_the_victim_enemy_map(self):
        # ``statisticTakeBuff`` picks the map by faction: the two heroes are enemies here.
        self.core.add_buff(self.target, 1011064, self.spell, 1000)
        self.assertEqual(self.target.take_recent_enemy_buff, {11: self.combat.tick})
        self.assertEqual(self.target.take_recent_friend_buff, {})

    def test_friendly_buff_records_the_caster_in_the_friend_map(self):
        # A same-faction pair needs its own match; mutating ``faction`` invalidates the
        # registered identity the buff clock checks.
        from test_roster_runtime import combat_for
        combat = combat_for([1001, 1001])
        self.addCleanup(combat.close)
        combat.heroes[12].faction = combat.heroes[11].faction
        combat.hero_identities[12] = (combat.heroes[12].unit_id, combat.heroes[12].actor_guid,
                                      combat.heroes[12].faction)
        core = combat.enable_kits(seed=0)
        core.add_buff(combat.heroes[12], 1011064, Spell(100121, 'spl2', 1000, caster_guid=11), 1000)
        self.assertEqual(combat.heroes[12].take_recent_friend_buff, {11: combat.tick})
        self.assertEqual(combat.heroes[12].take_recent_enemy_buff, {})

    def test_take_buff_speed_down_records_victim_side_control_time(self):
        # 1001116 has an explicit negative ``speed`` attr; its control row is unported, so
        # the victim-side accounting is exercised through the same ported function.
        from server.combat_gateway import kit_core
        buff = type('Buff', (), dict(max_duration=1500))()
        self.core._statistic_take_buff(self.target, self.caster, buff, kit_core.BUFFS[1001116])
        self.assertEqual(self.target.be_controlled_time_detail['speed_down'], 1500)
        self.assertEqual(self.target.take_recent_enemy_buff, {11: self.combat.tick})

    def test_self_buff_does_not_record_itself(self):
        # Source guards the take-buff statistic on ``spell.caster``; a self-cast still
        # records the caster's own GUID, which the assist resolver filters by faction.
        self.core.add_buff(self.caster, 1011064, self.spell, 1000)
        self.assertEqual(self.caster.take_recent_enemy_buff, {})
        self.assertEqual(self.caster.take_recent_friend_buff, {11: self.combat.tick})


class DamageTotals(unittest.TestCase):
    """``statisticMakeDamage``/``statisticTakeDamage`` source totals."""

    setUp = CureStatistics.setUp

    def hit(self, amount=100, kind=3):
        return self.damage.deal_damage(dict(type=kind, base=amount), self.caster,
                                       self.spell, [self.target])

    def test_hero_hit_updates_make_and_take_totals_without_self_damage(self):
        self.hit(100)
        self.assertEqual(self.caster.make_total_damage, 100)
        self.assertEqual(self.caster.make_hero_total_damage, 100)
        self.assertEqual(self.target.take_total_damage, 100)
        self.assertEqual(self.target.take_hero_total_damage, 100)
        self.assertEqual(self.target.take_damage_detail, {11: 100})
        self.assertEqual(self.target.take_damage_recent[-1][1:], (11, 100121, 3, 100))
        self.assertEqual(self.target.be_attacked, {11: self.combat.tick})
        self.assertEqual(self.caster.last_make_damage_tick, self.combat.tick)
        self.assertEqual(self.target.last_take_damage_tick, self.combat.tick)

    def test_self_damage_records_no_statistics_at_all(self):
        self.damage.deal_damage(dict(type=3, base=100), self.caster, self.spell, [self.caster])
        self.assertEqual((self.caster.make_total_damage, self.caster.make_hero_total_damage), (0, 0))
        self.assertEqual((self.caster.take_total_damage, self.caster.take_hero_total_damage), (0, 0))
        self.assertEqual(self.caster.take_damage_recent, deque())

    def test_damage_totals_accumulate_and_recent_window_is_bounded(self):
        from server.combat_gateway.combat_damage import MAKE_DAMAGE_EFFECT_DURATION
        self.hit(100)
        self.combat.tick += MAKE_DAMAGE_EFFECT_DURATION + 1
        self.hit(50)
        self.assertEqual((self.caster.make_total_damage, self.target.take_total_damage), (150, 150))
        # The source window drops entries older than ``MAKE_DAMAGE_EFFECT_DURATION``.
        self.assertEqual(len(self.target.take_damage_recent), 1)
        self.assertEqual(self.target.take_damage_detail, {11: 150})

    def test_snapshot_projects_recent_damage_and_totals_as_json(self):
        self.hit(100)
        value = json.loads(json.dumps(self.combat.snapshot()))
        row = next(h for h in value['heroes'] if h['guid'] == 12)
        self.assertEqual(row['take_total_damage'], 100)
        self.assertEqual(row['take_hero_total_damage'], 100)
        self.assertEqual(row['take_damage_detail'], {'11': 100})
        self.assertEqual(len(row['take_damage_recent']), 1)


if __name__ == '__main__':
    unittest.main()
