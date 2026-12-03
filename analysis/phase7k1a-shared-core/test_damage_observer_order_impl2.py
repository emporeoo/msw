"""Independent source observer-order probes against the sealed Sol1 tree."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'phase7k2-roster-shell'))
from test_roster_runtime import combat_for
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage


class ObserverOrder(unittest.TestCase):
    def setUp(self):
        self.combat = combat_for([1001, 1001])
        self.combat.enable_kits()
        self.core = self.combat.kits
        self.attacker, self.victim = self.combat.heroes[12], self.combat.heroes[11]
        self.spell = Spell(100121, 'spl2', 999, caster_guid=12)
        self.combat.tick = 1234

    def tearDown(self):
        self.combat.close()

    def state(self):
        return (self.attacker.damage_made, self.attacker.last_make_damage_tick,
                self.victim.last_take_damage_tick, dict(self.victim.be_attacked),
                self.attacker.enter_combat_status, self.victim.enter_combat_status)

    def hit(self, victim=None):
        KitDamage(self.core).deal_damage(dict(type=3, base=10), self.attacker,
                                        self.spell, [victim or self.victim])

    def test_both_source_observers_precede_damage_statistics_and_timestamps(self):
        before, seen = self.state(), []
        for guid, event in ((12, 'ON_MAKE_DAMAGE'), (11, 'ON_TAKE_DAMAGE')):
            self.core.event_subscribe(guid, 'order', event, 0,
                lambda cb, target, args: seen.append((target.guid, self.state())))
        self.hit()
        self.assertEqual(seen, [(12, before), (11, before)])
        self.assertEqual(self.attacker.damage_made, before[0] + 10)
        self.assertEqual(self.attacker.last_make_damage_tick, 1234)
        self.assertEqual(self.victim.last_take_damage_tick, 1234)

    def test_source_hit_notification_follows_post_damage_observers(self):
        seen = []
        self.core.event_subscribe(12, 'order', 'ON_MAKE_DAMAGE', 0,
            lambda cb, target, args: seen.append([name for name, _ in self.combat.events]))
        self.hit()
        self.assertNotIn('NotifyHitedByHero', seen[0])
        self.assertIn('NotifyHitedByHero', [name for name, _ in self.combat.events])

    def test_source_self_hit_does_not_enter_combat_or_record_enemy_statistics(self):
        before = (self.attacker.damage_made, self.attacker.last_make_damage_tick,
                  self.attacker.last_take_damage_tick, dict(self.attacker.be_attacked),
                  self.attacker.enter_combat_status)
        self.hit(self.attacker)
        self.assertEqual((self.attacker.damage_made, self.attacker.last_make_damage_tick,
                          self.attacker.last_take_damage_tick, self.attacker.be_attacked,
                          self.attacker.enter_combat_status), before)


if __name__ == '__main__':
    unittest.main()
