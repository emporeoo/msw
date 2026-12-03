"""Source veto before critical/shield spending, on actual Spell damage."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_final_damage_impl2 import FinalDamage
from server.combat_gateway.kit_damage import attribute
import damage_veto_source_impl2 as evidence


class DamageVeto(unittest.TestCase):
    setUp = FinalDamage.setUp
    sub = FinalDamage.sub
    hit = FinalDamage.hit

    def test_source_regenerates(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_actual_spell_veto_payload_preserves_source_misspelling(self):
        seen = []
        def veto(args):
            seen.append(dict(args))
            args['hanle_result'].append(True)
        self.sub(12, 'ON_BEFORE_DEAL_DAMAGE', veto)
        before = self.victim.health
        self.assertEqual(self.hit(), (0, 0))
        self.assertEqual(self.victim.health, before)
        self.assertEqual(set(seen[0]), set(evidence.derive()['arguments']))
        self.assertIs(seen[0]['attacker'], self.attacker)
        self.assertIs(seen[0]['victim'], self.victim)
        self.assertIs(seen[0]['event_spell'], self.spell)

    def test_only_first_handler_result_controls_veto(self):
        self.sub(12, 'ON_BEFORE_DEAL_DAMAGE', lambda args: args['hanle_result'].extend([False, True]))
        self.assertEqual(self.hit(), (100, 100))

    def test_empty_result_keeps_ordinary_damage(self):
        self.sub(12, 'ON_BEFORE_DEAL_DAMAGE', lambda args: None)
        self.assertEqual(self.hit(), (100, 100))

    def test_veto_does_not_spend_shield_resource_or_critical_preroll(self):
        self.core.add_buff(self.victim, 1001512, self.spell, 3000)
        self.spell.is_normal_crit = True
        before = attribute(self.victim, 'shield'), self.victim.resource, self.core.random.draws
        self.sub(12, 'ON_BEFORE_DEAL_DAMAGE', lambda args: args['hanle_result'].append(True))
        self.assertEqual(self.hit(), (0, 0))
        self.assertEqual((attribute(self.victim, 'shield'), self.victim.resource, self.core.random.draws), before)
        self.assertIs(self.spell.is_normal_crit, True)

    def test_veto_skips_all_late_stages_even_on_addition(self):
        self.sub(12, 'ON_BEFORE_DEAL_DAMAGE', lambda args: args['hanle_result'].append(True))
        seen = []
        self.sub(11, 'ON_FINAL_BEFORE_MAKE_DAMAGE', lambda args: seen.append(args))
        self.assertEqual(self.hit(sub_type=5), (0, 0))
        self.assertEqual(seen, [])

    def test_veto_publishes_before_type_immunity(self):
        seen = []
        self.victim.immune_true_damage = True
        self.sub(12, 'ON_BEFORE_DEAL_DAMAGE', lambda args: seen.append(args['event_spell']))
        self.hit()
        self.assertEqual(seen, [self.spell])


del FinalDamage

if __name__ == '__main__':
    unittest.main()
