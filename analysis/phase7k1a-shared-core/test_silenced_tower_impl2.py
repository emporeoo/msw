"""Owned silence through a real decoded normal attack against the existing tower domain."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import load, ROOT
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.movement import Movement
from server.combat_gateway.tests.test_phase7h2_hero_combat import send_attack
from server.combat_gateway.combat_damage import UnsupportedCombat

fixture = load('silenced_tower_fixture_impl2', ROOT / 'analysis/phase7i1-tower-combat/fixture.py')


class SilencedTower(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = fixture.full_match()
        self.addCleanup(self.combat.close)
        self.combat.enable_kits()
        self.hero = self.combat.heroes[11]
        self.target = self.combat.towers.target(24)
        self.hero.x, self.hero.z = self.target.x + 10, self.target.z
        self.hero.pos_snapshot.clear()
        self.hero.pos_snapshot.append((self.hero.x, self.hero.z))
        self.movement = Movement(11, self.hero.actor_guid, self.hero.x, self.hero.z, 36)
        self.combat.attacks.bind_owner(self.movement)
        self.runtime.register_lane(self.movement, 1)

    def test_actual_owned_silence_allows_tower_attack_to_damage(self):
        spell = Spell(100121, 'spl2', 999, caster_guid=11)
        self.combat.kits.add_buff(self.hero, 1011064, spell, 0)
        before = self.target.health
        self.assertTrue(send_attack(self.combat, self.movement, self.target)['queued'])
        fixture.advance(self.runtime, 400)
        self.assertLess(self.target.health, before)
        hit = next(row for row in self.combat.attacks.results if row['event'] == 'hit')
        self.assertTrue(hit['applied'])
        self.assertFalse(hit.get('rejected', False))

    def test_opaque_silence_does_not_bypass_tower_guard(self):
        self.hero.active_combat_effects = {'silence'}
        with self.assertRaises(UnsupportedCombat):
            self.combat.attacks.validate(self.hero, self.target)


if __name__ == '__main__':
    unittest.main()
