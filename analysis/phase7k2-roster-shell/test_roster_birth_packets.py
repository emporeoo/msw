"""Source pre-passive birth packing on all91 registered roster states."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_roster_runtime import combat_for, DATA
import extract_birth_packets
from server.combat_gateway import roster_birth
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.collision import f32
from server.combat_gateway.static_world import DATA as STARTUP, unit_frame
from server.combat_gateway.tests.test_selection_accept import unpack


class RosterBirthPackets(unittest.TestCase):
    def setUp(self):
        self.combat = combat_for(DATA['accepted_heroes'])

    def tearDown(self):
        self.combat.close()

    def test_source_packet_derivation_matches_both_saved_artifacts(self):
        derived = json.loads(json.dumps(extract_birth_packets.derive()))
        self.assertEqual(derived, json.loads(extract_birth_packets.TARGET.read_text()))
        self.assertEqual(derived['unit_templates'], json.loads(
            extract_birth_packets.PRODUCTION.read_text())['unit_templates'])

    def test_every_roster_packet_keeps_actual_identity_birth_resources_and_mods(self):
        for hero in self.combat.heroes.values():
            with self.subTest(hero=hero.unit_id):
                before = (len(self.combat.events), deepcopy(hero.attributes), self.combat.guids.next_guid)
                values = unpack(roster_birth.frame(self.combat, hero.guid))
                self.assertEqual(len(values), 22)
                self.assertEqual(values[:3], [hero.guid, hero.unit_id, hero.faction])
                self.assertEqual(values[10], hero.actor_guid)
                self.assertEqual(values[-1], 245)
                self.assertEqual(values[7][2], int(hero.health * 100))
                self.assertEqual(values[7][3], f32(hero.mana))
                self.assertEqual(values[7][13], f32(hero.resource))
                self.assertEqual(values[7][0], hero.level)
                self.assertEqual(values[8][6], int(hero.max_health * 1000))
                self.assertEqual((len(self.combat.events), hero.attributes, self.combat.guids.next_guid), before)

    def test_existing_five_legacy_birth_packets_match_exactly(self):
        for hero in self.combat.heroes.values():
            if str(hero.unit_id) not in STARTUP['unit_templates']:
                continue
            with self.subTest(hero=hero.unit_id):
                record = dict(guid=hero.guid, unit_id=hero.unit_id, faction=hero.faction,
                              actor_guid=hero.actor_guid, x=hero.x, z=hero.z, yaw=hero.orientation)
                self.assertEqual(roster_birth.frame(self.combat, hero.guid).encode(), unit_frame(record).encode())

    def test_changed_lifecycle_or_attributes_refuse_without_mutation(self):
        hero = self.combat.heroes[11]
        for field, value in (('level', 2), ('health', 0), ('layer', 1), ('status', 0),
                             ('resource', 12), ('gold', 301), ('actor_guid', 999),
                             ('x', float('nan')), ('in_different_space', 1)):
            with self.subTest(field=field):
                old = getattr(hero, field)
                setattr(hero, field, value)
                try:
                    with self.assertRaises(UnsupportedCombat):
                        roster_birth.frame(self.combat, 11)
                finally:
                    setattr(hero, field, old)
        self.combat.tick = 1
        with self.assertRaises(UnsupportedCombat):
            roster_birth.frame(self.combat, 11)
        self.assertFalse(self.combat.events)


if __name__ == '__main__':
    unittest.main()
