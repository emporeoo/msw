"""Source combined hit-FX producer (``sfx_system.CombineCreateHitFx``).

Pinned source: ``damage_action.py`` ``_DamageHitSfx`` (:96) is called inside the target
loop after the dead/invincible/immune skip and before the damage branch, and
``Action_DealDamage`` promotes ``crit_hit_sfx_index`` when the spell is already a
normal critical. ``sfx_system.py`` buffers a non-coexistence row per target (replacing)
and appends coexistence rows, then publishes both once per frame as opcode 58
(``UpdateFrame_NotifyCreateHitFx`` :51).
"""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import test_final_damage_impl2 as final
from server.combat_gateway.kit_core import SPELLS, Spell
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.combat_damage import UnsupportedCombat


def frames(combat, start, name):
    return [frame for event, frame in combat.events[start:] if event == name]


class HitFx(unittest.TestCase):
    def setUp(self):
        self.combat = final.combat_for([1001, 1001])
        self.addCleanup(self.combat.close)
        self.core = self.combat.enable_kits(seed=0)
        self.attacker, self.victim = self.combat.heroes[11], self.combat.heroes[12]
        self.spell = Spell(100101, 'atk1', 1000, caster_guid=11)
        self.damage = KitDamage(self.core)

    def hit(self, targets=None, **kwargs):
        return self.damage.deal_damage(dict(type=3, base=100), self.attacker, self.spell,
                                       targets or [self.victim], **kwargs)

    def test_hit_buffers_one_row_per_victim_and_flushes_once_per_frame(self):
        self.hit(fx_proto_index=0)
        self.assertEqual(self.combat.hit_fx_by_target, {12: (11, 12, 100101, 0)})
        self.assertEqual(self.combat.hit_fx, [])
        mark = len(self.combat.events)
        self.combat.flush_hit_fx()
        rows = frames(self.combat, mark, 'NotifyCombineCreateFxTypeHit')
        self.assertEqual(len(rows), 1)
        self.assertEqual(self.combat.hit_fx_by_target, {})
        self.combat.flush_hit_fx()
        self.assertEqual(frames(self.combat, mark, 'NotifyCombineCreateFxTypeHit'), rows)

    def test_no_index_means_no_fx_and_no_frame(self):
        self.hit()
        self.assertEqual((self.combat.hit_fx_by_target, self.combat.hit_fx), ({}, []))
        mark = len(self.combat.events)
        self.combat.flush_hit_fx()
        self.assertEqual(frames(self.combat, mark, 'NotifyCombineCreateFxTypeHit'), [])

    def test_out_of_range_index_is_silently_ignored_like_source(self):
        # 100101 has two hit_sfx rows, so index 2 is out of range.
        self.assertEqual(len(SPELLS[100101]['hit_sfx']), 2)
        self.hit(fx_proto_index=2)
        self.assertEqual(self.combat.hit_fx_by_target, {})

    def test_second_non_coexistence_hit_replaces_the_pending_row(self):
        self.hit(fx_proto_index=0)
        self.hit(fx_proto_index=1)
        self.assertEqual(list(self.combat.hit_fx_by_target.values()), [(11, 12, 100101, 1)])

    def test_two_victims_keep_independent_rows(self):
        # A second registered hero victim: same match, distinct GUID.
        second = self.combat.heroes[11]
        self.combat.heroes[12], second = self.victim, self.combat.heroes[12]
        self.hit([self.victim], fx_proto_index=0)
        self.assertEqual(list(self.combat.hit_fx_by_target), [12])
        self.hit([self.attacker], fx_proto_index=0)
        self.assertEqual(list(self.combat.hit_fx_by_target), [12, 11])

    def test_coexistence_rows_append_and_publish_in_a_second_frame(self):
        from unittest.mock import patch
        rows = [dict(SPELLS[100101]['hit_sfx'][0]), dict(SPELLS[100101]['hit_sfx'][1])]
        rows[1]['is_coexistence'] = True
        with patch.dict(SPELLS[100101], hit_sfx=rows):
            self.hit(fx_proto_index=1)
        self.assertEqual(self.combat.hit_fx, [(11, 12, 100101, 1)])
        self.assertEqual(self.combat.hit_fx_by_target, {})
        mark = len(self.combat.events)
        self.combat.flush_hit_fx()
        self.assertEqual(len(frames(self.combat, mark, 'NotifyCombineCreateFxTypeHit')), 1)

    def test_dead_and_immune_targets_produce_no_fx(self):
        self.victim.invincible = True
        self.hit(fx_proto_index=0)
        self.assertEqual(self.combat.hit_fx_by_target, {})
        self.victim.invincible = False
        self.victim.is_dead = True
        self.hit(fx_proto_index=0)
        self.assertEqual(self.combat.hit_fx_by_target, {})

    def test_critical_spell_promotes_the_crit_fx_index(self):
        from unittest.mock import patch
        proto = dict(SPELLS[100101], crit_hit_sfx_index=1)
        with patch.dict(SPELLS[100101], proto):
            self.spell.is_normal_crit = True
            self.hit(fx_proto_index=0)
        self.assertEqual(self.combat.hit_fx_by_target, {12: (11, 12, 100101, 1)})

    def test_malformed_index_and_row_are_refused_before_any_buffer(self):
        for bad in (-1, 1.0, '0'):
            with self.subTest(bad=bad):
                with self.assertRaises(UnsupportedCombat):
                    self.hit(fx_proto_index=bad)
        self.assertEqual(self.combat.hit_fx_by_target, {})
        from unittest.mock import patch
        with patch.dict(SPELLS[100101], hit_sfx=[dict(attach='chest')]):
            with self.assertRaises(UnsupportedCombat):
                self.hit(fx_proto_index=0)
        self.assertEqual(self.combat.hit_fx_by_target, {})

    def test_refused_victim_leaves_no_buffered_fx_row(self):
        # The port's ``_victim`` fail-closed gate has no source counterpart, so it must
        # run before the FX buffer or a refusal leaks a row that a later frame publishes.
        stranger = type('Soldier', (), dict(guid=999, unit_type=4, is_dead=False,
                                            invincible=False, immune_damage=False))()
        with self.assertRaises(UnsupportedCombat):
            self.hit([stranger], fx_proto_index=0)
        self.assertEqual((self.combat.hit_fx_by_target, self.combat.hit_fx), ({}, []))

    def test_refused_cure_leaves_no_buffered_fx_row(self):
        self.core.subscribe(self.core.heroes[11], 'ON_DAMAGE_DODGE', 'x', lambda **_: None)
        with self.assertRaises(UnsupportedCombat):
            self.damage.deal_cure(dict(type=5, base=100), self.attacker, self.spell,
                                  [self.victim], fx_proto_index=0)
        self.assertEqual((self.combat.hit_fx_by_target, self.combat.hit_fx), ({}, []))

    def test_flush_publishes_the_opcode_58_payload_and_is_json_safe(self):
        self.hit(fx_proto_index=0)
        mark = len(self.combat.events)
        self.combat.flush_hit_fx()
        name, frame = self.combat.events[mark]
        self.assertEqual(name, 'NotifyCombineCreateFxTypeHit')
        # The notify envelope is method index 8; the opcode lives in the packed payload.
        self.assertEqual(frame.method_index, 8)
        from server.combat_gateway.kit_notify import pack
        self.assertEqual(frame.payload, pack('NotifyCombineCreateFxTypeHit',
                                             [(11, 12, 100101, 0)]).payload)
        value = json.loads(json.dumps(self.combat.snapshot()))
        self.assertNotIn('hit_fx_by_target', value)
        self.assertEqual(self.combat.hit_fx_by_target, {})

    def test_cure_emits_fx_only_after_the_zero_cure_skip(self):
        self.victim.health -= 500
        self.damage.deal_cure(dict(type=5, base=0), self.attacker, self.spell, [self.victim],
                              fx_proto_index=0)
        self.assertEqual(self.combat.hit_fx_by_target, {})
        self.damage.deal_cure(dict(type=5, base=100), self.attacker, self.spell, [self.victim],
                              fx_proto_index=0)
        self.assertEqual(self.combat.hit_fx_by_target, {12: (11, 12, 100101, 0)})

    def test_reduce_resource_emits_fx_only_after_the_zero_reduction_skip(self):
        self.victim.mana = 100
        self.damage.reduce_resource(dict(type=4, base=0), self.attacker, self.spell,
                                    [self.victim], fx_proto_index=0)
        self.assertEqual(self.combat.hit_fx_by_target, {})
        self.damage.reduce_resource(dict(type=4, base=10), self.attacker, self.spell,
                                    [self.victim], fx_proto_index=0)
        self.assertEqual(self.combat.hit_fx_by_target, {12: (11, 12, 100101, 0)})

    def test_damage_dispatch_forwards_the_index_to_cure_and_reduce_rows(self):
        self.victim.health -= 500
        self.damage.deal_damage(dict(type=5, base=100), self.attacker, self.spell,
                                [self.victim], fx_proto_index=0)
        self.assertEqual(self.combat.hit_fx_by_target, {12: (11, 12, 100101, 0)})
        self.combat.hit_fx_by_target.clear()
        self.victim.mana = 100
        self.damage.deal_damage(dict(type=4, base=10), self.attacker, self.spell,
                                [self.victim], fx_proto_index=0)
        self.assertEqual(self.combat.hit_fx_by_target, {12: (11, 12, 100101, 0)})

    def test_cure_and_reduce_reject_a_malformed_index_before_mutation(self):
        for method, proto in ((self.damage.deal_cure, dict(type=5, base=100)),
                              (self.damage.reduce_resource, dict(type=4, base=10))):
            with self.subTest(method=method.__name__):
                with self.assertRaises(UnsupportedCombat):
                    method(proto, self.attacker, self.spell, [self.victim], fx_proto_index=-1)
                self.assertEqual(self.combat.hit_fx_by_target, {})


if __name__ == '__main__':
    unittest.main()
