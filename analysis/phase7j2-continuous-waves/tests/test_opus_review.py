"""Opus review regressions: late human lane replay and match-bounded caster evidence."""
from collections import Counter
import importlib.util
from pathlib import Path
import unittest

from server.combat_gateway.movement import Movement

PHASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('j2_review_fixture', PHASE / 'fixture.py')
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)
spec = importlib.util.spec_from_file_location('j2_review_capture', PHASE / 'evaluate_live_continuous.py')
capture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(capture)


def paired_humans(schedule):
    """The single-lane fixture with hero 12 flagged human, as a paired match flags it."""
    combat, runtime = fixture.full_match(schedule=schedule)
    combat.heroes[12].human = True
    cursor = 0
    for tick in fixture.frames(9000):
        runtime.advance_to(tick)
        cursor, _ = runtime.drain(cursor, 1, 11)
    return combat, runtime, cursor


def bind_late(runtime, combat):
    hero = combat.heroes[12]
    movement = Movement(hero.guid, hero.actor_guid, hero.x, hero.z, 36)
    runtime.register_lane(movement, hero.faction, assets=fixture.prior._assets)
    # GameplayStart starts a newly bound lane at the retained journal base.
    return runtime.drain(runtime.journal_base, hero.faction, 12)


class LateHumanLaneTests(unittest.TestCase):
    def test_late_lane_replays_whole_journal_like_first_wave(self):
        replays = {}
        for schedule in ('first', 'continuous'):
            combat, runtime, _ = paired_humans(schedule)
            try:
                self.assertEqual(runtime.journal_base, 0)
                live = sorted(unit.guid for unit in combat.wave_units.values())
                self.assertEqual(len(live), 4)
                end, frames = bind_late(runtime, combat)
                created = [name for name, _ in frames if name == 'NotifyCreateUnit']
                self.assertEqual(len(created), 4)
                replays[schedule] = frames
                if schedule == 'continuous':
                    # Both human lanes have now drained, so compaction resumes.
                    self.assertEqual((runtime.journal, runtime.journal_base), ([], end))
            finally:
                combat.close()
        self.assertEqual(replays['first'], replays['continuous'])

    def test_departed_unbound_human_releases_retained_journal(self):
        combat, runtime, cursor = paired_humans('continuous')
        try:
            retained = len(runtime.journal)
            self.assertGreater(retained, 0)
            self.assertFalse(runtime.unregister_lane(12))
            self.assertEqual((runtime.journal, runtime.journal_base), ([], cursor))
        finally:
            combat.close()

    def test_single_human_compaction_is_unchanged(self):
        combat, runtime = fixture.full_match()
        try:
            cursor = 0
            for tick in fixture.frames(9000):
                runtime.advance_to(tick)
                cursor, _ = runtime.drain(cursor, 1, 11)
            self.assertEqual((runtime.journal, runtime.journal_base), ([], cursor))
            self.assertGreater(cursor, 0)
        finally:
            combat.close()


class DeletedCasterEvidenceTests(unittest.TestCase):
    def test_none_caster_consumes_the_deleted_casters_emitted_reward(self):
        rest = [11, 5, {}, {}, True, False, False, False, 248]
        live, gone = dict(args=[174] + rest), dict(args=[186] + rest)
        sent = [live, gone]
        available = Counter(capture.helpers.fingerprint(row['args']) for row in sent)
        # The first available emission belongs to a caster this match has not deleted.
        self.assertIs(capture.deleted_caster_match([None] + rest, sent, available, {186}), gone)
        self.assertIsNone(capture.deleted_caster_match([None] + rest, sent, available, set()))
        self.assertIsNone(capture.deleted_caster_match([186] + rest, sent, available, {186}))
        available[capture.helpers.fingerprint(gone['args'])] = 0
        self.assertIsNone(capture.deleted_caster_match([None] + rest, sent, available, {186}))


if __name__ == '__main__':
    unittest.main()
