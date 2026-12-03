"""Probe: are the three source assist-enhance maps populated in the accepted 7H-2 suite?

``ExtractAssistsInfo`` folds ``attacker.take_recent_friend_buff``,
``attacker.be_supported_dict`` and ``victim.take_recent_enemy_buff`` into the assist
list. Those maps are only written by the kit paths (``_statistic_take_buff``,
``_take_cure``), so if the accepted non-kit fixtures never populate them, wiring the
source logic in is additive for every accepted case.
"""
import sys
import unittest

sys.path.insert(0, '.')
sys.path.insert(0, 'server/combat_gateway/tests')

import test_phase7h2_hero_combat as h2
from server.combat_gateway import combat_damage

NAMES = ('take_recent_friend_buff', 'take_recent_enemy_buff', 'be_supported_dict')
observations = {'kills': 0, 'nonempty': 0, 'kits_enabled': 0}

original_recipients = combat_damage.CombatDamage._hero_reward_recipients


def wrapped(self, attacker, victim):
    observations['kills'] += 1
    if self.kits is not None:
        observations['kits_enabled'] += 1
    for hero in (attacker, victim):
        for name in NAMES:
            if getattr(hero, name, None):
                observations['nonempty'] += 1
    return original_recipients(self, attacker, victim)


combat_damage.CombatDamage._hero_reward_recipients = wrapped

suite = unittest.defaultTestLoader.loadTestsFromModule(h2)
result = unittest.TextTestRunner(verbosity=0).run(suite)
print('tests run', result.testsRun, 'OK' if result.wasSuccessful() else 'FAIL')
print(observations)
