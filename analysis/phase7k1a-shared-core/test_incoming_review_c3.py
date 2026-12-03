"""Independent boundary probes of the sealed implementer2 damage continuation."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_final_damage_impl2 import FinalDamage
from server.combat_gateway.hero_attributes import AttrMod
from server.combat_gateway.kit_core import Spell


class IncomingReview(unittest.TestCase):
    setUp = FinalDamage.setUp
    sub = FinalDamage.sub
    hit = FinalDamage.hit

    def test_health_veto_preserves_earlier_source_vampire_cure(self):
        self.attacker.attributes.mods['all_vamp'] = AttrMod(org=.3)
        self.attacker.health -= 200
        before = self.attacker.health, self.victim.health
        self.sub(12, 'ON_BEFORE_CAL_HEALTH',
                 lambda args: args['event_reduce_calc_lst'].append(0))
        later = []
        self.sub(12, 'ON_BEFORE_TAKE_FATAL_DAMAGE', lambda args: later.append(args))
        self.sub(12, 'ON_TAKE_DAMAGE', lambda args: later.append(args))
        self.hit(10000)
        self.assertGreater(self.attacker.health, before[0])
        self.assertEqual(self.victim.health, before[1])
        self.assertEqual(later, [])
        self.assertFalse(self.combat.damage_batch)
        self.assertFalse(self.combat.death_queue)

    def test_source_health_callback_snapshot_precedes_callback_mutation(self):
        seen = []
        def callback(args):
            seen.append((args['event_real_damage'], args['event_health_reduce']))
            self.victim.health = 50
            args['event_reduce_calc_lst'].append(.25)
        self.sub(12, 'ON_BEFORE_CAL_HEALTH', callback)
        self.hit()
        self.assertEqual(seen, [(100, 100)])
        self.assertEqual(self.victim.health, 25)

    def test_nonempty_false_proxy_veto_does_not_emit_zero_damage_observers(self):
        self.victim.health = 20
        self.sub(12, 'ON_BEFORE_TAKE_FATAL_DAMAGE',
                 lambda args: args['is_proxy_list'].append(False))
        later = []
        self.sub(11, 'ON_MAKE_DAMAGE', lambda args: later.append(args))
        self.hit()
        self.assertEqual(later, [])
        self.assertEqual(self.victim.health, 20)
        self.assertEqual(self.attacker.make_damage_detail, {})

    def test_passive_damage_does_not_allocate_or_emit_exposure(self):
        self.spell = Spell(100151, 'splp', 1000, caster_guid=11)
        before = self.combat.guids.next_guid
        self.hit()
        self.assertNotIn('NotifyVisionBlown', [name for name, _ in self.combat.events])
        self.assertEqual(self.combat.guids.next_guid, before)


del FinalDamage

if __name__ == '__main__':
    unittest.main()
