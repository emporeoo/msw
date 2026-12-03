"""Source ``ExtractAssistsInfo`` enhance-map assist resolution.

Pinned source: ``gcore/systems/statistic_system.py:140-208``. After the damage-history
loop the resolver folds three recency maps into ``enhance_dict`` - the attacker's
``take_recent_friend_buff``, the attacker's ``be_supported_dict`` and the victim's
``take_recent_enemy_buff`` - filtered by ``assist_start_tick_time`` (defaulting to
``tick - MAKE_DAMAGE_EFFECT_DURATION``), keeps the newest tick per GUID, sorts descending
and appends units not already in the assist list. The final pass removes same-faction and
self entries.
"""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parents[1] / 'server/combat_gateway/tests'))
from server.combat_gateway.tests.test_phase7h1_hero_death import engine_fixture, kill
from server.combat_gateway.combat_damage import MAKE_DAMAGE_EFFECT_DURATION


class EnhanceAssists(unittest.TestCase):
    def setUp(self):
        self.engine, self.runtime, _ = engine_fixture()
        self.attacker = self.engine.heroes[11]
        self.victim = self.engine.heroes[16]

    def resolve(self):
        return self.engine._hero_reward_recipients(self.attacker, self.victim)

    def test_empty_maps_leave_the_damage_history_result_unchanged(self):
        assists, recipients = self.resolve()
        self.assertEqual(assists, [])
        self.assertTrue(all(hero.guid != self.victim.guid for hero in recipients))

    def test_victim_enemy_buff_map_grants_an_assist_without_damage(self):
        helper = self.engine.heroes[12]
        helper.faction = self.attacker.faction
        self.victim.take_recent_enemy_buff[helper.guid] = self.engine.tick
        assists, _ = self.resolve()
        self.assertEqual([hero.guid for hero in assists], [helper.guid])

    def test_attacker_friend_buff_map_grants_an_assist(self):
        helper = self.engine.heroes[12]
        helper.faction = self.attacker.faction
        self.attacker.take_recent_friend_buff[helper.guid] = self.engine.tick
        assists, _ = self.resolve()
        self.assertEqual([hero.guid for hero in assists], [helper.guid])

    def test_attacker_supported_map_grants_an_assist(self):
        helper = self.engine.heroes[12]
        helper.faction = self.attacker.faction
        self.attacker.be_supported_dict[helper.guid] = self.engine.tick
        assists, _ = self.resolve()
        self.assertEqual([hero.guid for hero in assists], [helper.guid])

    def test_expired_map_entries_are_filtered_by_the_assist_window(self):
        helper = self.engine.heroes[12]
        helper.faction = self.attacker.faction
        self.victim.take_recent_enemy_buff[helper.guid] = (
            self.engine.tick - MAKE_DAMAGE_EFFECT_DURATION - 1)
        self.assertEqual(self.resolve()[0], [])

    def test_newest_tick_wins_and_ordering_is_descending(self):
        first, second = self.engine.heroes[12], self.engine.heroes[13]
        first.faction = second.faction = self.attacker.faction
        self.victim.take_recent_enemy_buff[first.guid] = self.engine.tick - 5
        self.victim.take_recent_enemy_buff[second.guid] = self.engine.tick - 1
        assists, _ = self.resolve()
        self.assertEqual([hero.guid for hero in assists], [second.guid, first.guid])

    def test_same_faction_and_self_entries_are_excluded(self):
        same_faction = self.engine.heroes[12]
        same_faction.faction = self.victim.faction
        self.victim.take_recent_enemy_buff[same_faction.guid] = self.engine.tick
        self.victim.take_recent_enemy_buff[self.attacker.guid] = self.engine.tick
        self.assertEqual(self.resolve()[0], [])

    def test_unregistered_guid_is_ignored(self):
        self.victim.take_recent_enemy_buff[999] = self.engine.tick
        self.assertEqual(self.resolve()[0], [])

    def test_assist_start_override_replaces_the_default_window(self):
        helper = self.engine.heroes[12]
        helper.faction = self.attacker.faction
        self.victim.take_recent_enemy_buff[helper.guid] = self.engine.tick - 10
        self.victim.assist_start_tick_time = self.engine.tick
        self.assertEqual(self.resolve()[0], [])
        self.victim.assist_start_tick_time = None
        self.assertEqual([hero.guid for hero in self.resolve()[0]], [helper.guid])

    def test_damage_history_and_enhance_entries_are_deduplicated(self):
        helper = self.engine.heroes[12]
        helper.faction = self.attacker.faction
        self.victim.be_attacked[helper.guid] = self.engine.tick
        self.victim.take_recent_enemy_buff[helper.guid] = self.engine.tick
        assists, _ = self.resolve()
        self.assertEqual([hero.guid for hero in assists], [helper.guid])

    def test_enhance_assist_is_counted_and_rewarded_by_the_kill_path(self):
        helper = self.engine.heroes[12]
        helper.faction = self.attacker.faction
        helper.x, helper.z = self.victim.x + 500, self.victim.z
        self.victim.take_recent_enemy_buff[helper.guid] = self.engine.tick
        kill(self.engine)
        self.engine.advance(66)
        self.assertEqual(helper.assist_count, 1)
        self.assertEqual(self.engine.deaths[0]['assists'], [helper.guid])
        self.assertIn('12', self.engine.deaths[0]['rewards'])


if __name__ == '__main__':
    unittest.main()
