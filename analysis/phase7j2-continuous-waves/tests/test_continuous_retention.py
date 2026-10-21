"""Absolute drains preserve slow recipients and scope while releasing consumed rows."""
from types import SimpleNamespace
import unittest

from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.match_runtime import ALL, FACTION, RECIPIENT
from server.combat_gateway.tests.test_phase7h1_hero_death import engine_fixture


def fixture(continuous=True, waves=True):
    combat, runtime, _ = engine_fixture(extra_human={16})
    if waves:
        combat.enable_waves()
        if continuous:
            combat.waves.schedule = 'continuous'
    return combat, runtime


def lane(runtime, guid, faction):
    movement = SimpleNamespace(unit_guid=guid, actor_guid=guid)
    return runtime.register_lane(movement, faction)


class ContinuousRetentionTests(unittest.TestCase):
    def test_slow_lane_preserves_all_scopes_until_its_drain(self):
        combat, runtime = fixture()
        lane(runtime, 11, 1)
        lane(runtime, 16, 2)
        runtime._append(ALL, 'all', b'a')
        runtime._append(FACTION(1), 'f1', b'b')
        runtime._append(RECIPIENT(16), 'owner2', b'c')
        one, frames = runtime.drain(0, 1, 11)
        self.assertEqual((one, frames), (3, [('all', b'a'), ('f1', b'b')]))
        self.assertEqual(len(runtime.journal), 3)
        two, frames = runtime.drain(0, 2, 16)
        self.assertEqual((two, frames), (3, [('all', b'a'), ('owner2', b'c')]))
        self.assertEqual(runtime.journal, [])
        runtime._append(ALL, 'next', b'd')
        self.assertEqual(runtime.drain(one, 1, 11), (4, [('next', b'd')]))
        self.assertEqual(runtime.drain(two, 2, 16), (4, [('next', b'd')]))
        with self.assertRaises(ValueError):
            runtime.drain(0, 1, 11)
        combat.close()

    def test_departed_lane_stops_holding_unread_journal(self):
        combat, runtime = fixture()
        lane(runtime, 11, 1)
        lane(runtime, 16, 2)
        runtime._append(ALL, 'all', b'a')
        self.assertEqual(runtime.drain(0, 1, 11)[0], 1)
        self.assertTrue(runtime.unregister_lane(16))
        self.assertEqual(runtime.journal, [])
        self.assertEqual(runtime.drain(1, 1, 11), (1, []))
        combat.close()

    def test_recorder_registered_before_frames_keeps_its_unread_tail(self):
        combat, runtime = fixture()
        lane(runtime, 11, 1)
        cursor = runtime.register_consumer('recorder')
        runtime._append(ALL, 'a', b'a')
        runtime.drain(0, 1, 11)
        runtime._append(FACTION(1), 'b', b'b')
        runtime.drain(1, 1, 11)
        self.assertEqual(len(runtime.journal), 2)
        cursor, frames = runtime.drain(cursor, 1, consumer='recorder')
        self.assertEqual((cursor, frames), (2, [('a', b'a'), ('b', b'b')]))
        # Opus review: human 16 has not bound a lane yet, so it must still replay from 0.
        self.assertEqual((len(runtime.journal), runtime.journal_base), (2, 0))
        self.assertFalse(runtime.unregister_lane(16))
        self.assertEqual((runtime.journal, runtime.journal_base), ([], 2))
        runtime.unregister_consumer('recorder')
        combat.close()

    def test_combat_runtime_and_recorder_both_drain_before_scope_rebase(self):
        combat, runtime = fixture()
        cursor = combat.register_event_consumer('recorder')
        combat.events.extend([('all', b'a'), ('f1', b'b'), ('owner2', b'c')])
        combat.event_factions[1] = 1
        combat.event_recipients[2] = 16
        runtime._copy_combat()
        self.assertEqual(len(combat.events), 3)
        self.assertEqual(combat.events_since(cursor, consumer='recorder'),
                         (3, [(None, 'all', b'a'), (1, 'f1', b'b'),
                              (('RECIPIENT', 16), 'owner2', b'c')]))
        self.assertEqual((combat.events, combat.event_factions, combat.event_recipients),
                         ([], {}, {}))
        combat.event_factions[len(combat.events)] = 2
        combat.events.append(('f2', b'd'))
        combat.event_recipients[len(combat.events)] = 11
        combat.events.append(('owner1', b'e'))
        cursor, frames = combat.frames_since(3, 2, consumer='recorder')
        self.assertEqual((cursor, frames), (5, [('f2', b'd')]))
        self.assertEqual(len(combat.events), 2)
        runtime._copy_combat()
        self.assertEqual(combat.events, [])
        self.assertEqual(runtime.drain(0, 1, 11)[1],
                         [('all', b'a'), ('f1', b'b'), ('owner1', b'e')])
        with self.assertRaises(UnsupportedCombat):
            combat.events_since(0)
        combat.close()

    def test_partial_compaction_preserves_unread_scope_indices(self):
        combat, runtime = fixture()
        combat.register_event_consumer('slow', 0)
        combat.events.extend([('a', b'a'), ('b', b'b')])
        runtime._copy_combat()
        combat.events.extend([('f2', b'c'), ('owner1', b'd')])
        combat.event_factions[2] = 2
        combat.event_recipients[3] = 11
        combat.register_event_consumer('later', 2)
        combat.unregister_event_consumer('slow')
        self.assertEqual(combat.event_base, 2)
        self.assertEqual(combat.events_since(2, consumer='later')[1],
                         [(2, 'f2', b'c'), (('RECIPIENT', 11), 'owner1', b'd')])
        runtime._copy_combat()
        self.assertEqual(combat.events, [])
        combat.close()

    def test_continuous_diagnostics_are_capped_but_keep_latest_rows(self):
        combat, _ = fixture()
        owners = (combat, combat.attacks, combat.soldier_ai,
                  combat.soldier_combat, combat.waves)
        for owner in owners:
            owner.results = list(range(5000))
        combat.deaths = list(range(5000))
        combat._trim_diagnostics()
        for owner in owners:
            self.assertEqual(owner.results, list(range(2952, 5000)))
        self.assertEqual(combat.deaths, list(range(2952, 5000)))
        combat.close()

    def test_historical_modes_retain_complete_history(self):
        for waves in (False, True):
            with self.subTest(waves=waves):
                combat, runtime = fixture(continuous=False, waves=waves)
                combat.events.extend([('a', b'a'), ('b', b'b')])
                runtime._copy_combat()
                runtime.drain(0)
                self.assertEqual(runtime.drain(0)[0], 2)
                self.assertEqual(combat.frames_since(0)[0], 2)
                self.assertEqual(len(runtime.journal), 2)
                self.assertEqual(len(combat.events), 2)
                combat.results = list(range(5000))
                combat._trim_diagnostics()
                self.assertEqual(len(combat.results), 5000)
                combat.close()

    def test_deleted_soldier_attribution_is_released_after_late_missile(self):
        combat, _ = fixture()
        hero = combat.heroes[11]
        hero.be_attacked.update({16: 100, 90001: 100})
        combat._trim_diagnostics()
        self.assertEqual(hero.be_attacked, {16: 100})
        combat.close()

    def test_building_attacker_snapshot_releases_deleted_soldier_objects(self):
        combat, _ = fixture()
        retained, deleted = object(), object()
        combat.wave_units[90001] = retained
        attackers = {90001: retained, 90002: deleted}
        combat.towers = SimpleNamespace(targets={}, results=[],
                                       buildings=SimpleNamespace(combat_attackers=attackers))
        combat._trim_diagnostics()
        self.assertEqual(attackers, {90001: retained})
        combat.wave_units.clear()
        combat.towers = None
        combat.close()

    def test_teardown_resets_retained_state_and_absolute_bases(self):
        combat, runtime = fixture()
        combat.events.append(('a', b'a'))
        runtime._copy_combat()
        runtime.drain(0)
        combat.close()
        self.assertEqual((runtime.journal, runtime.journal_base, runtime.journal_consumers),
                         ([], 0, {}))
        self.assertEqual((combat.events, combat.event_base, combat.event_consumers),
                         ([], 0, {}))


if __name__ == '__main__':
    unittest.main()
