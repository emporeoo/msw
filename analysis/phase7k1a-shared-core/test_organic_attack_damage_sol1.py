"""Decoded organic attacks consume source critical and lifesteal modifiers."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from server.combat_gateway.tests.test_phase7h2_hero_combat import organic, send_attack, at
from test_kit_core_v2 import events


class OrganicDamage(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime, self.hero, self.target, self.movement = organic()
        self.addCleanup(self.combat.close)
        self.combat.enable_kits(seed=123)
        self.core = self.combat.kits

    def hit(self):
        self.assertTrue(send_attack(self.combat, self.movement, self.target)['queued'])
        at(self.runtime, 400)
        result = next(row for row in self.combat.attacks.results if row['event'] == 'hit')
        self.assertFalse(result.get('rejected', False), result)
        self.assertTrue(result['applied'])
        return result

    def test_source_damage_consumer_contract_reproduces(self):
        import json
        import organic_attack_source_sol1 as evidence
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_critical_modifier_reaches_real_animation_hit_and_wire_flag(self):
        self.core.attributes.modify(self.hero, 'crit', 'val', 1)
        before = self.target.health
        self.hit()
        expected = int(self.hero.attack_damage * 2
                       * (1 - self.target.armor / (500 + self.target.armor)))
        self.assertEqual(before - self.target.health, expected)
        rows = [row for name, args in events(self.combat) if name == 'NotifyDamageList' for row in args[0]]
        self.assertTrue(next(row for row in rows if row[1] == self.target.guid)[5])

    def test_attack_lifesteal_heals_from_actual_primary_hit(self):
        self.combat.economy.modify_health(self.hero, -500, notify=False)
        self.core.attributes.modify(self.hero, 'atk_vamp', 'val', .25)
        before, health = self.target.health, self.hero.health
        self.hit()
        damage = before - self.target.health
        self.assertEqual(self.hero.health - health, damage * .25)
        cures = [args for name, args in events(self.combat) if name == 'NotifyUnitCure']
        self.assertEqual(len(cures), 1)

    def test_secondary_damage_does_not_duplicate_primary_lifesteal(self):
        other = self.combat.heroes[17]
        other.x, other.z = self.hero.x + 15, self.hero.z + 2
        other.pos_snapshot.clear()
        other.pos_snapshot.append((other.x, other.z))
        self.combat.economy.modify_health(self.hero, -500, notify=False)
        self.core.attributes.modify(self.hero, 'atk_vamp', 'val', .25)
        before, other_before, health = self.target.health, other.health, self.hero.health
        result = self.hit()
        self.assertEqual(len(result['victims']), 2)
        self.assertLess(other.health, other_before)
        self.assertEqual(self.hero.health - health, (before - self.target.health) * .25)
        self.assertEqual(sum(name == 'NotifyUnitCure' for name, _ in self.combat.events), 1)

    def test_unported_damage_subscriber_still_refuses_before_health_or_heal(self):
        self.combat.economy.modify_health(self.hero, -500, notify=False)
        self.core.attributes.modify(self.hero, 'atk_vamp', 'val', .25)
        self.core.subscribe(self.core.heroes[11], 'ON_BEFORE_MAKE_DAMAGE', 'blocked', lambda **kw: None)
        before = self.hero.health, self.target.health
        send_attack(self.combat, self.movement, self.target)
        at(self.runtime, 400)
        hit = next(row for row in self.combat.attacks.results if row['event'] == 'hit')
        self.assertTrue(hit.get('rejected'), hit)
        self.assertEqual((self.hero.health, self.target.health), before)


if __name__ == '__main__':
    unittest.main()
