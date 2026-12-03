"""One source-shaped RNG stream across collection APIs and real damage/cure owners."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import random_acceptance_source_k1a as evidence
import test_final_damage_impl2 as final
from server.combat_gateway.kit_core import SPELLS, Spell
from server.combat_gateway.kit_random import MatchRandom
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.combat_damage import UnsupportedCombat
from test_kit_core_v2 import events


class RandomAcceptance(unittest.TestCase):
    def setUp(self):
        self.combat = final.combat_for([1001, 1001])
        self.addCleanup(self.combat.close)
        self.core = self.combat.enable_kits(seed=0)
        self.attacker, self.victim = self.combat.heroes[11], self.combat.heroes[12]
        self.spell = Spell(100121, 'spl2', 999, caster_guid=11)
        self.damage = KitDamage(self.core)

    def test_source_consumer_inventory_reproduces(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_six_draw_apis_and_three_lifecycle_dispositions(self):
        value = evidence.derive()
        self.assertEqual(set(value['source_functions']), set(evidence.API) | {'__init__', 'Release', 'seed'})
        for method in evidence.API.values():
            self.assertTrue(callable(getattr(MatchRandom, method)))
        self.assertEqual(set(value['lifecycle']), {'initialization', 'seed', 'Release'})
        before = self.core.random.snapshot()
        with self.assertRaises(UnsupportedCombat):
            self.combat.enable_kits(seed=1)
        self.assertEqual(self.core.random.snapshot(), before)

    def test_ten_original_content_checklists_have_no_direct_random_calls(self):
        value = evidence.derive()
        content = [row for path, row in value['content_and_services'].items() if '/spells/' in path]
        self.assertEqual(len(content), 10)
        self.assertTrue(all(row['calls'] == [] for row in content))
        observed = {(row['function'], row['call'].split('(')[0])
            for path, owner in value['content_and_services'].items() if '/systems/' in path or '/action/' in path
            for row in owner['calls']}
        self.assertEqual(observed, {
            ('Action_DealCure', 'core_env.random_system.RollChance'),
            ('_CheckCanDodge', 'self.cur_env.random_system.RollChance'),
            ('CalcSpellCrit', 'self.cur_env.random_system.RollChance'),
            ('DealDamage', 'self.cur_env.random_system.RollChance'),
            ('DamageIsDodge', 'random.random'),
            ('SelectOneTarget', 'self.cur_env.random_system.Choice')})

    def test_collection_damage_and_cure_share_one_seeded_stream(self):
        rng = self.core.random
        self.assertEqual(rng.choice(['a', 'b', 'c']), 'c')
        values = [0, 1, 2, 3]
        rng.shuffle(values)
        self.assertEqual(values, [2, 0, 1, 3])
        self.assertEqual(rng.sample(range(8), 3), [4, 2, 7])
        self.assertEqual(rng.randint(-2, 2), -1)
        self.assertEqual(rng.uniform(10, 20), 14.765969541523559)
        self.assertEqual(rng.draws, 9)
        self.core.attributes.modify(self.attacker, 'crit', 'val', .8)
        attack = Spell(100101, 'atk1', 1000, caster_guid=11)
        seen = []
        for guid in (11, 12):
            self.core.subscribe(self.core.heroes[guid], 'ON_TAKE_DAMAGE', 'rng-trace',
                lambda **kw: seen.append((kw['event_target'].guid, kw['event_is_crit'])))
        self.damage.deal_damage(SPELLS[100101]['damage'][0], self.attacker, attack,
                                [self.victim, self.attacker])
        self.assertEqual((seen, rng.draws), ([(12, True), (11, False)], 11))
        self.attacker.health -= 500
        self.victim.health -= 500
        cure = SPELLS[100121]['damage'][2]
        self.damage.deal_cure(cure, self.attacker, self.spell, [self.attacker, self.victim])
        self.assertEqual(rng.draws, 11)
        mark = len(self.combat.events)
        self.damage.deal_cure(dict(cure, cure_can_crit=True), self.attacker, self.spell,
                             [self.attacker, self.victim])
        self.assertEqual(rng.draws, 12)
        self.assertEqual(self.core.snapshot()['random'], dict(seed=0, draws=12,
            policy='replacement-server integer seed; original seed unknown'))
        self.assertEqual(rng.uniform(0, 1), .28183784439970383)
        packets = [args for name, args in events(self.combat, mark) if name == 'NotifyUnitCure']
        self.assertEqual(len(packets), 2)
        self.assertEqual([p[4] for p in packets], [True, True])

    def test_ineligible_damage_does_not_draw_or_shift_next_cure_roll(self):
        self.victim.immune_true_damage = True
        self.damage.deal_damage(dict(type=3, base=1, can_crit=True), self.attacker, self.spell, [self.victim])
        self.assertEqual(self.core.random.draws, 0)
        self.damage.deal_cure(dict(type=5, base=1, cure_can_crit=True), self.attacker,
                             self.spell, [self.attacker, self.victim])
        self.assertEqual(self.core.random.draws, 1)
        self.assertEqual(self.core.random.uniform(0, 1), .7579544029403025)

    def test_pre_rolled_and_forced_critical_damage_do_not_consume_draws(self):
        for preroll, force in ((True, False), (False, False), (None, True)):
            self.spell.is_normal_crit = preroll
            self.damage.deal_damage(dict(type=3, base=1, can_crit=True), self.attacker,
                                   self.spell, [self.victim], force_crit=force)
        self.assertEqual(self.core.random.draws, 0)
        self.assertIsNone(self.spell.is_normal_crit)

    def test_large_sample_mapping_and_tuple_fallback_keep_draw_accounting(self):
        rng = MatchRandom(0)
        with patch.object(rng._generator, 'random', side_effect=[0, 0, .5]):
            self.assertEqual(rng.sample(tuple(range(100)), 2), [0, 50])
        self.assertEqual(rng.draws, 3)
        self.assertEqual(set(rng.sample({'a': 1, 'b': 2}, 2)), {'a', 'b'})
        self.assertEqual(rng.draws, 5)

    def test_cure_extra_critical_chance_is_shared_and_preserves_metadata(self):
        for unit in (self.attacker, self.victim):
            unit.health -= 500
        metadata = dict(extra_crit=1., tag='retained')
        mark = len(self.combat.events)
        result = self.damage.deal_cure(dict(type=5, base=10, cure_can_crit=True),
            self.attacker, self.spell, [self.attacker, self.victim], extra_info=metadata)
        packets = [args for name, args in events(self.combat, mark) if name == 'NotifyUnitCure']
        self.assertEqual((result, self.core.random.draws), ((40, 20), 1))
        self.assertEqual([p[4] for p in packets], [True, True])
        self.assertEqual(metadata, dict(extra_crit=1., tag='retained'))

    def test_cure_routed_through_damage_drops_extra_crit_like_source(self):
        # Pinned Action_DealDamage dispatches to Action_DealCure without forwarding
        # extra_info (0e910edd.py:10), so the bonus cannot reach a cure row that is
        # reached through damage. The direct-cure producer is e28b19dd.py:35.
        self.core.attributes.modify(self.attacker, 'crit', 'val', 1.)
        self.attacker.health -= 100
        mark = len(self.combat.events)
        self.damage.deal_damage(dict(type=5, base=10, cure_can_crit=True), self.attacker,
            self.spell, [self.attacker], extra_info=dict(extra_crit=-2.))
        packets = [args for name, args in events(self.combat, mark) if name == 'NotifyUnitCure']
        self.assertEqual([p[4] for p in packets], [True])
        # crit 1.0 still crits through the shared roll, so crit_bonus doubles the cure;
        # only the dropped -2.0 metadata bonus is at stake here.
        self.assertEqual((self.core.random.draws, packets[0][2]), (1, 20))

    def test_empty_cure_does_not_read_extra_critical_metadata_or_draw(self):
        self.assertEqual(self.damage.deal_cure(dict(type=5, base=10, cure_can_crit=True),
            self.attacker, self.spell, [], extra_info=object()), (0, 0))
        self.assertEqual(self.core.random.draws, 0)

    def test_core_teardown_cancels_rng_consumers_without_inventing_reseed(self):
        rng = self.core.random
        before = rng.snapshot()
        self.core._later(1, lambda: rng.uniform(0, 1))
        self.core.close()
        self.core.advance(100)
        self.assertEqual(rng.snapshot(), before)
        self.assertFalse(self.core.timers)


if __name__ == '__main__':
    unittest.main()
