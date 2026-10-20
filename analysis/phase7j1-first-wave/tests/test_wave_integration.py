import importlib.util
from pathlib import Path
import unittest

PHASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('j1_integration_fixture', PHASE / 'fixture.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)
from server.combat_gateway.wave_spawn import DATA
from server.combat_gateway.tests.test_selection_accept import unpack


class SpawnTests(unittest.TestCase):
    def test_source_due_then_next_frame_lane_round_robin_and_faction_order(self):
        combat, runtime = fixture.full_match()
        fixture.drive(runtime, 8000)
        self.assertEqual(len(combat.wave_units), 0)
        self.assertEqual(len(combat.waves.trace), 4)
        fixture.drive(runtime, 8066)
        created = [r for r in combat.waves.trace if r['event'] == 'create']
        self.assertEqual([(r['faction'], r['way'], r['tick']) for r in created],
                         [(2, 1, 8066), (1, 1, 8066)])
        fixture.drive(runtime, 8133)
        created = [r for r in combat.waves.trace if r['event'] == 'create']
        self.assertEqual([(r['faction'], r['way']) for r in created[-2:]], [(2, 3), (1, 3)])
        combat.close()

    def test_full24_one_pass_cap_and_creation_visibility(self):
        combat, runtime = fixture.full_match()
        fixture.drive(runtime, 40000)
        created = [r for r in combat.waves.trace if r['event'] == 'create']
        self.assertEqual(len(created), 24)
        self.assertEqual(len({r['guid'] for r in created}), 24)
        self.assertEqual({r['event_id'] for r in created}, {r['event_id'] for r in DATA['events']})
        self.assertEqual(combat.waves.direct_kill_damage, 24)
        packets = [unpack(f) for n, f in combat.events if n == 'NotifyCreateUnit']
        self.assertEqual(len(packets), 24)
        for packet in packets:
            self.assertTrue(packet[6][packet[2] - 1])
            self.assertEqual(packet[-1], 245)
        events = [unpack(f) for n, f in combat.events if n == 'NotifySoldierEvent']
        self.assertEqual(len(events), 4)
        from server.combat_gateway.building_entities import unit_ref
        first = {}
        for packet in packets:
            key = (packet[2], 42 if packet[1] in (4039, 4041, 4122, 4124) else 41)
            first.setdefault(key, packet[0])
        self.assertEqual(events, [[unit_ref(guid), 472] for guid in first.values()])
        self.assertTrue(any(not all(p[6]) for p in packets))
        combat.close()

    def test_sight_refresh_retains_until_fade_then_emits_leave(self):
        combat, runtime = fixture.full_match()
        fixture.drive(runtime, 8066)
        unit = next(u for u in combat.wave_units.values() if u.faction == 1)
        combat.ai_movement.stop(unit.guid)
        unit.x = unit.z = 0.0
        observer = combat.heroes[16]
        observer.x, observer.z = 0.0, 10.0
        now = combat.tick + 100
        combat.wave_sight.advance(now)
        self.assertTrue(combat.wave_visible(2, unit))
        entered = dict(combat.ai_movement.step(67))[2]
        self.assertEqual([r[1] for r in entered if r[0] == unit.guid], [4, 2])
        observer.x = observer.z = 1000.0
        combat.wave_sight.advance(now + 300)
        self.assertTrue(combat.wave_visible(2, unit))
        combat.wave_sight.advance(now + 400)
        self.assertFalse(combat.wave_visible(2, unit))
        left = dict(combat.ai_movement.step(67))[2]
        self.assertEqual([r[1:] for r in left if r[0] == unit.guid], [[4, 0, 0, 0]])
        combat.close()

    def test_melee_soldier_approaches_building_footprint_and_attacks(self):
        from copy import deepcopy
        combat, runtime = fixture.full_match()
        target = combat.towers.target(24)
        event = deepcopy(next(e for e in DATA['events'] if e['unit_id'] == 4124))
        event['pos'] = [target.x - 45, 0, target.z]
        soldier = combat.waves.create(event, 0)
        combat.waves.events.clear()
        combat.ai_movement.stop(soldier.guid)
        fixture.drive(runtime, 6000)
        casts = [row for row in combat.soldier_combat.results
                 if row['event'] == 'cast' and row['target'] == target.guid]
        self.assertTrue(casts)
        self.assertLess(target.health, target.max_health)
        self.assertTrue(any(row['event'] == 'hit' and row['target'] == target.guid
                            for row in combat.soldier_combat.results))
        combat.close()

    def test_disabled_180s_has_no_wave_records_or_guids(self):
        combat, runtime = fixture.full_match(enabled=False)
        fixture.drive(runtime, 180000)
        self.assertIsNone(combat.waves)
        self.assertFalse(combat.wave_units)
        self.assertFalse(combat.ai_movement.movers)
        self.assertFalse({'NotifyAIMovement', 'NotifySoldierCastSpell',
                          'NotifySoldierStopCastSpell', 'NotifySoldierEvent'} &
                         {n for n, _ in combat.events})
        combat.close()

    def test_over_and_teardown_and_other_match_isolation(self):
        combat, runtime = fixture.full_match()
        other, other_runtime = fixture.full_match()
        fixture.drive(runtime, 9000)
        positions = [(u.x, u.z) for u in combat.wave_units.values()]
        combat.game_over = True
        fixture.drive(runtime, 10000)
        self.assertEqual(positions, [(u.x, u.z) for u in combat.wave_units.values()])
        self.assertFalse(other.wave_units)
        combat.close()
        self.assertFalse(combat.ai_movement.movers)
        self.assertFalse(combat.soldier_ai.states)
        self.assertFalse(combat.soldier_combat.missiles)
        other.close()


if __name__ == '__main__':
    unittest.main()
