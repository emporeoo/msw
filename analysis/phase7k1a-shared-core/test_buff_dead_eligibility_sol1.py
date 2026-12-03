"""Source dead-hero eligibility, before creating any buff-owned effect or timer."""
import hashlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
from server.combat_gateway import kit_core
from review_source_sol2 import functions


class DeadBuffEligibility(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core = self.combat.kits
        self.hero = self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.hero.is_dead = True

    def tearDown(self):
        self.combat.close()

    def test_timed_nonreserved_shield_does_not_create_effect_timer_or_notify(self):
        before = self.combat.guids.next_guid, list(self.core.timers), list(self.combat.events)
        calls = []
        self.core.subscribe(self.kit, 'ON_ADDED_BUFF', 'add', lambda **_: calls.append('added'))
        with patch.dict(kit_core.BUFFS[1001512], max_duration=3000, force_reserve_on_died=False):
            buff = self.core.add_buff(self.hero, 1001512, None, 1000)
        self.assertIsNone(buff)
        self.assertEqual((self.combat.guids.next_guid, self.core.timers, self.combat.events), before)
        self.assertFalse(self.kit.buffs)
        self.assertFalse(self.kit.shields)
        self.assertFalse(calls)

    def test_reserved_timed_shield_is_allowed_on_dead_hero_and_expires(self):
        with patch.dict(kit_core.BUFFS[1001512], max_duration=3000, force_reserve_on_died=True):
            buff = self.core.add_buff(self.hero, 1001512, None, 1000)
            self.assertIsNotNone(buff)
            self.assertTrue(buff.shield_effects)
            self.combat.tick = 1000
            self.core.advance(1000)
            self.assertTrue(buff.is_released)
            self.assertFalse(self.kit.buffs)

    def test_source_checks_proto_duration_even_when_caller_supplies_positive_duration(self):
        with patch.dict(kit_core.BUFFS[100161], max_duration=0, force_reserve_on_died=False):
            buff = self.core.add_buff(self.hero, 100161, None, 1000)
            self.assertIsNotNone(buff)
            self.assertEqual(buff.expire, 1000)
            self.assertTrue(self.hero.attributes.matches(self.hero))

    def test_dead_refusal_does_not_refresh_an_existing_timed_buff(self):
        self.hero.is_dead = False
        with patch.dict(kit_core.BUFFS[1001512], max_duration=3000, force_reserve_on_died=False):
            buff = self.core.add_buff(self.hero, 1001512, None, 1000)
            self.hero.is_dead = True
            before = buff.expire, buff.timer, len(self.combat.events)
            self.assertIsNone(self.core.add_buff(self.hero, 1001512, None, 5000))
            self.assertEqual((buff.expire, buff.timer, len(self.combat.events)), before)

    def test_source_branch_fingerprint(self):
        body = functions('gcore/systems/buff_system.py', ('CheckCanAddBuff',))['CheckCanAddBuff']
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest(),
                         '8e20083f44832356ed18ffe5aadf51bd4d98e6cd0dfeaacc06117a773257bf2f')


if __name__ == '__main__':
    unittest.main()
