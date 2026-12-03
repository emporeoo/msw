"""Source spell-distance modifiers across learning and player replication."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase7k2-roster-shell'))
from test_kit_core_v2 import match, events
from test_roster_runtime import combat_for, DATA
from test_roster_learning import LEARNING
from server.combat_gateway.combat_damage import UnsupportedCombat
import spell_distance_source_sol1 as evidence


class SpellDistance(unittest.TestCase):
    def test_source_contract_reproduces(self):
        import json
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_default_captain_modifier_notification_and_removal(self):
        combat, _ = match()
        self.addCleanup(combat.close)
        core, hero = combat.kits, combat.heroes[11]
        self.assertTrue(core.learn(11, 'spl2'))
        base = core.spell_distance(11, 100121)
        start = len(combat.events)
        core.attributes.modify(hero, 'spell_distance', 'val', 5)
        self.assertEqual(core.spell_distance(11, 100121), base + 5)
        notifications = [(i, frame) for i, (name, frame) in enumerate(combat.events[start:], start)
                         if name == 'NotifySpellDistance']
        self.assertEqual(len(notifications), 1)
        index, _ = notifications[0]
        self.assertEqual(combat.event_recipients[index], 11)
        payload = next(args for name, args in events(combat, start) if name == 'NotifySpellDistance')
        self.assertIn([100121, base + 5], payload[1])
        core.attributes.modify(hero, 'spell_distance', 'val', 5, is_add=False)
        self.assertEqual(core.spell_distance(11, 100121), base)
        self.assertIsNone(core.heroes[11].cur_spell)

    def test_all91_learning_notifications_apply_flat_and_percent_distance(self):
        combat = combat_for(DATA['accepted_heroes'])
        self.addCleanup(combat.close)
        combat.enable_kits()
        core = combat.kits
        for hero in combat.heroes.values():
            with self.subTest(hero=hero.unit_id):
                combat.economy.add_unit_exp(hero, 10 ** 8)
                core.attributes.modify(hero, 'spell_distance', 'val', 4)
                core.attributes.modify(hero, 'spell_distance', 'pct', .25)
                kit = core.heroes[hero.guid]
                for slot in sorted(LEARNING['heroes'][str(hero.unit_id)]):
                    if slot == 'splp':
                        continue
                    while hero.spell_point and slot in hero.spell_up_lv:
                        start = len(combat.events)
                        self.assertTrue(core.learn(hero.guid, slot))
                        sid = kit.slots[slot]
                        proto = LEARNING['spells'][str(sid)]
                        expected = (proto['distance'] + 4) * 1.25 if 'distance' in proto else 0
                        self.assertEqual(core.spell_distance(hero.guid, sid), expected)
                        payload = next(args for name, args in events(combat, start)
                                       if name == 'NotifySpellLvState')
                        self.assertEqual(payload[3], [[slot, sid, expected]])
                if hero.unit_id == 1043:
                    self.assertEqual(core.spell_distance(hero.guid, kit.slots['spl1']), 82.5)

    def test_switch_distances_and_locks_use_current_source_rows(self):
        combat = combat_for([1025])
        self.addCleanup(combat.close)
        combat.enable_kits()
        core, hero = combat.kits, combat.heroes[11]
        combat.economy.add_unit_exp(hero, 10 ** 8)
        self.assertTrue(core.learn(11, 'spl2'))
        core.attributes.modify(hero, 'spell_distance', 'lock', 23)
        kit = core.heroes[11]
        for sid in list(kit.slots.values()) + list(kit.switches):
            if 'distance' in LEARNING['spells'].get(str(sid), {}):
                self.assertEqual(core.spell_distance(11, sid), 23)
        self.assertTrue(core.learn(11, 'spl2'))
        self.assertEqual(core.spell_distance(11, kit.slots['spl2']), 23)

    def test_attack_distance_and_unknown_spell_stay_fail_closed(self):
        combat, _ = match()
        self.addCleanup(combat.close)
        core, hero = combat.kits, combat.heroes[11]
        before = len(combat.events), dict(hero.attributes.mods)
        with self.assertRaises(UnsupportedCombat):
            core.attributes.modify(hero, 'atk_distance', 'val', 5)
        with self.assertRaises(UnsupportedCombat):
            core.spell_distance(11, 99999999)
        self.assertEqual((len(combat.events), hero.attributes.mods), before)

    def test_nonregistered_hero_distance_trigger_refuses_before_mutation(self):
        combat, _ = match()
        self.addCleanup(combat.close)
        hero = next(hero for hero in combat.heroes.values() if hero.guid not in combat.kits.heroes)
        before = len(combat.events), dict(hero.attributes.mods)
        with self.assertRaises(UnsupportedCombat):
            combat.kits.attributes.modify(hero, 'spell_distance', 'val', 5)
        self.assertEqual((len(combat.events), hero.attributes.mods), before)

    def test_fixed_distance_teleport_metadata_stays_unmodified_and_uncastable(self):
        combat, _ = match()
        self.addCleanup(combat.close)
        core, hero = combat.kits, combat.heroes[11]
        core.heroes[11].slots['summoner1'] = 10005
        core.attributes.modify(hero, 'spell_distance', 'val', 20)
        self.assertEqual(core.spell_distance(11, 10005), 42.5)
        with self.assertRaises(UnsupportedCombat):
            core.command(11, 'summoner1', (1, 2))


if __name__ == '__main__':
    unittest.main()
