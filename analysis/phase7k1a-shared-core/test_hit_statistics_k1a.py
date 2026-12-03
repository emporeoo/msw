"""Source cast/hit correlation across victims, immunity, vetoes and repeated damage."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_final_damage_impl2 as final
import test_nonhero_spell_damage as nonhero
from server.combat_gateway.kit_core import Spell
import hit_statistics_source_k1a as evidence


class HitStatistics(unittest.TestCase):
    setUp = final.FinalDamage.setUp
    hit = final.FinalDamage.hit
    sub = final.FinalDamage.sub

    def cast(self, guid=None):
        if guid is not None:
            self.spell = Spell(100121, 'spl2', guid, caster_guid=11)
        self.core.statistic_cast(self.attacker, self.spell)

    def hero_detail(self):
        return self.attacker.spell_2_hero_detail[100121][12]

    def test_source_fingerprints(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_cast_hit_consumes_global_guid_once_and_accumulates_damage(self):
        self.cast()
        self.hit(10)
        self.hit(20)
        self.assertEqual(self.attacker.spell_detail[100121], [1, 1, 30, set()])
        self.assertEqual(self.hero_detail(), {1: 1, 2: 30, 3: [999]})

    def test_hit_without_registered_cast_still_counts_per_hero(self):
        self.hit(10)
        self.assertEqual(self.attacker.spell_detail[100121], [0, 0, 10, set()])
        self.assertEqual(self.hero_detail(), {1: 1, 2: 10, 3: [999]})

    def test_two_hero_victims_have_independent_hits(self):
        self.cast()
        self.hit(10)
        self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell, [self.attacker])
        self.assertEqual(self.attacker.spell_detail[100121][1], 1)
        self.assertEqual(self.attacker.spell_2_hero_detail[100121][11], {1: 1, 2: 0, 3: [999]})
        self.assertEqual(self.hero_detail(), {1: 1, 2: 10, 3: [999]})

    def test_hero_hit_memory_keeps_five_and_old_guid_can_count_again(self):
        for guid in range(1000, 1006):
            self.cast(guid)
            self.hit(1)
        self.assertEqual(self.hero_detail(), {1: 6, 2: 6, 3: list(range(1001, 1006))})
        self.spell = Spell(100121, 'spl2', 1000, caster_guid=11)
        self.hit(1)
        self.assertEqual(self.hero_detail(), {1: 7, 2: 7, 3: [1002, 1003, 1004, 1005, 1000]})
        self.assertEqual(self.attacker.spell_detail[100121][1], 6)

    def test_immunity_and_early_veto_do_not_count_hits(self):
        self.cast()
        self.victim.immune_true_damage = True
        self.hit()
        self.assertEqual(self.attacker.spell_2_hero_detail, {})
        self.victim.immune_true_damage = False
        self.sub(12, 'ON_BEFORE_DEAL_DAMAGE', lambda args: args['hanle_result'].append(True))
        self.hit()
        self.assertEqual(self.attacker.spell_detail[100121][1], 0)
        self.assertEqual(self.hero_detail(), {1: 0, 2: 0, 3: []})

    def test_health_veto_keeps_earlier_hit_but_no_damage(self):
        self.cast()
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: args['event_reduce_calc_lst'].append(0))
        self.hit()
        self.assertEqual(self.attacker.spell_detail[100121], [1, 1, 0, set()])
        self.assertEqual(self.hero_detail(), {1: 1, 2: 0, 3: [999]})

    def test_hit_is_recorded_before_damage_callbacks(self):
        self.cast()
        seen = []
        self.sub(11, 'ON_BEFORE_MAKE_DAMAGE', lambda args: seen.append((
            self.attacker.spell_detail[100121][1], self.hero_detail()[1], self.hero_detail()[2])))
        self.hit(10)
        self.assertEqual(seen, [(1, 1, 0)])

    def test_direct_action_records_damage_without_calculated_hit(self):
        self.cast()
        self.damage.deal_damage(dict(type=7, base=10), self.attacker, self.spell, [self.victim])
        self.assertEqual(self.attacker.spell_detail[100121], [1, 0, 10, {999}])
        self.assertEqual(self.hero_detail(), {1: 0, 2: 10, 3: []})

    def test_damage_statistic_uses_removed_health_after_ratios(self):
        self.cast()
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', lambda args: args['event_reduce_calc_lst'].append(.5))
        self.hit(100)
        self.assertEqual(self.hero_detail()[2], 50)
        self.assertEqual(self.attacker.spell_detail[100121][2], 50)

    def test_dead_invincible_and_repeated_targets_do_not_add_hits(self):
        self.cast()
        self.victim.invincible = True
        self.hit()
        self.victim.invincible = False
        self.victim.is_dead = True
        self.hit()
        self.victim.is_dead = False
        self.damage.deal_damage(dict(type=3, base=10), self.attacker, self.spell,
            [self.victim], repeated_target_list=[12])
        self.assertEqual(self.attacker.spell_detail[100121], [1, 0, 0, {999}])
        self.assertEqual(self.attacker.spell_2_hero_detail, {})

    def test_two_spells_keep_independent_guid_and_damage_records(self):
        self.cast()
        self.hit(10)
        self.spell = Spell(100101, 'atk1', 1000, caster_guid=11)
        self.core.statistic_cast(self.attacker, self.spell)
        self.hit(20)
        self.assertEqual(self.attacker.spell_detail[100121], [1, 1, 10, set()])
        self.assertEqual(self.attacker.spell_detail[100101], [1, 1, 20, set()])
        self.assertEqual(self.attacker.spell_2_hero_detail[100101][12], {1: 1, 2: 20, 3: [1000]})


class NonheroHitStatistics(unittest.TestCase):
    setUp = nonhero.NonheroDamage.setUp
    tearDown = nonhero.NonheroDamage.tearDown
    soldier = nonhero.NonheroDamage.soldier

    def test_soldier_hit_counts_once_without_creating_hero_record(self):
        self.combat.kits.statistic_cast(self.hero, self.spell)
        target = self.soldier()
        self.damage.deal_damage(dict(type=3, base=10), self.hero, self.spell, [target, target])
        self.assertEqual(self.hero.spell_detail[100121], [1, 1, 20, set()])
        self.assertEqual(self.hero.spell_2_hero_detail, {})


if __name__ == '__main__':
    unittest.main()
