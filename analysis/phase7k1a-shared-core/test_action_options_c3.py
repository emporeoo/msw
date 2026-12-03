"""Direct damage and action context branches through source-shaped lifecycle owners."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_final_damage_impl2 import FinalDamage
from test_nonhero_spell_damage import NonheroDamage
from server.combat_gateway.kit_damage import attribute
from server.combat_gateway.combat_damage import UnsupportedCombat
import action_options_c3 as evidence


class ActionOptions(unittest.TestCase):
    setUp = FinalDamage.setUp
    sub = FinalDamage.sub

    def deal(self, proto=None, targets=None, **options):
        return self.damage.deal_damage(proto or dict(type=3, base=100), self.attacker,
            self.spell, [self.victim] if targets is None else targets, **options)

    def test_source_regenerates(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_direct_damage_skips_shield_critical_and_calculation_callbacks(self):
        self.core.add_buff(self.victim, 1001512, self.spell, 3000)
        before = attribute(self.victim, 'shield'), self.core.random.draws, self.victim.health
        seen = []
        self.sub(12, 'ON_BEFORE_DEAL_DAMAGE', lambda args: seen.append('calculation'))
        self.sub(12, 'ON_TAKE_DAMAGE', lambda args: seen.append('ordinary'))
        self.sub(12, 'ON_TAKE_ADDITION_DAMAGE', lambda args: seen.append(dict(args)))
        self.assertEqual(self.deal(dict(type=7, base=100), force_crit=True, base_ratio=4, extra=999), (100, 100))
        self.assertEqual(attribute(self.victim, 'shield'), before[0])
        self.assertEqual(self.core.random.draws, before[1])
        self.assertEqual(before[2] - self.victim.health, 100)
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0]['event_damage_without_shield'], 0)
        self.assertEqual(seen[0]['event_sub_type'], 5)
        self.assertFalse(self.combat.damage_batch[-1][6])

    def test_direct_damage_preserves_health_floor_and_nonlethal_options(self):
        self.victim.health = 20
        self.deal(dict(type=7, base=1000), make_death=False)
        self.assertEqual(self.victim.health, 1)
        self.assertFalse(self.combat.death_queue)

    def test_repeated_list_and_set_exclude_prior_guids_and_register_only_once(self):
        for repeated in ([], set()):
            before = self.victim.health
            self.assertEqual(self.deal(targets=[self.victim, self.victim], repeated_target_list=repeated), (100, 100))
            self.assertEqual(before - self.victim.health, 100)
            self.assertEqual(len(repeated), 1)
            self.assertIn(12, repeated)
            self.assertEqual(self.deal(repeated_target_list=repeated), (0, 0))

    def test_repeated_guid_is_recorded_even_for_an_invincible_target(self):
        repeated = []
        self.victim.invincible = True
        self.assertEqual(self.deal(repeated_target_list=repeated), (0, 0))
        self.assertEqual(repeated, [12])
        self.victim.invincible = False
        self.assertEqual(self.deal(repeated_target_list=repeated), (0, 0))

    def test_noncritical_extra_is_added_after_crit_and_kept_in_origin(self):
        self.assertEqual(self.deal(force_crit=True, extra_dont_crit_damage_proto=dict(base=50)), (250, 150))

    def test_noncritical_extra_gets_source_qwer_ratios_and_target_bonus_is_excluded(self):
        self.core.attributes.modify(self.attacker, 'qwer_spell_damage_ratio', 'val', .5)
        extra = dict(base=50, target_bonus=[dict(source=-50, power=.5)])
        self.assertEqual(self.deal(dict(type=1, base=100), force_crit=True,
            extra_dont_crit_damage_proto=extra)[1], 225)

    def test_noncritical_extra_reaches_precalculation_observers(self):
        seen = []
        self.sub(11, 'ON_BEFORE_MAKE_DAMAGE', lambda args: seen.append(args['event_damage']))
        self.deal(force_crit=True, extra_dont_crit_damage_proto=dict(base=50))
        self.assertEqual(seen, [250])

    def test_invalid_repeated_container_refuses_before_health_or_events(self):
        before = self.victim.health, len(self.combat.events)
        with self.assertRaises(UnsupportedCombat):
            self.deal(repeated_target_list=())
        self.assertEqual((self.victim.health, len(self.combat.events)), before)


class StructureDirect(unittest.TestCase):
    setUp = NonheroDamage.setUp
    tearDown = NonheroDamage.tearDown

    def test_direct_building_damage_keeps_health_and_structure_owner_without_ratio(self):
        target = self.combat.towers.target(24)
        before = target.health
        self.assertEqual(self.damage.deal_damage(dict(type=7, base=100), self.hero,
            self.spell, [target]), (100, 100))
        self.assertEqual(before - target.health, 100)
        self.assertEqual(self.hero.make_building_total_damage, 100)


del FinalDamage, NonheroDamage

if __name__ == '__main__':
    unittest.main()
