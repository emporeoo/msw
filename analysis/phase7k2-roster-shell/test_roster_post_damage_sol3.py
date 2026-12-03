"""Post-damage observers work for every source-roster hero as a registered kit victim.

This is integration evidence for the shared dispatch only: it shows the event reaches a
real roster victim, not that any hero's passive is implemented. See
``../phase7k1a-shared-core/POST_DAMAGE_EVENTS_CONTRACT_SOL3.md``.
"""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase7k1a-shared-core'))
from test_roster_runtime import combat_for, DATA
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage


class RosterPostDamageObservers(unittest.TestCase):
    def test_every_roster_hero_receives_the_victim_side_event(self):
        for hid in DATA['accepted_heroes']:
            with self.subTest(hero=hid):
                combat = combat_for([1001, hid])
                try:
                    combat.enable_kits()
                    core = combat.kits
                    attacker, victim = combat.heroes[11], combat.heroes[12]
                    seen = []
                    core.subscribe(core.heroes[12], 'ON_TAKE_DAMAGE', 'probe',
                                   lambda **kw: seen.append(kw))
                    before = victim.health
                    KitDamage(core).deal_damage(
                        dict(type=3, base=50), attacker,
                        Spell(100121, 'spl2', combat.guids.allocate(), caster_guid=11), [victim])
                    self.assertEqual(len(seen), 1, 'post-damage observer did not fire')
                    args = seen[0]
                    self.assertIs(args['event_caster'], attacker)
                    self.assertIs(args['event_target'], victim)
                    self.assertEqual(args['event_dmg_type'], 3)
                    self.assertEqual(args['event_real_damage'], before - victim.health)
                finally:
                    combat.close()


if __name__ == '__main__':
    unittest.main()
