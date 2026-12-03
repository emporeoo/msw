"""Real gateway evidence records the match seed and serializes supported casts."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.tests.test_movement import moving_session
from server.dev_gateway.capture import EvidenceWriter

HERE = Path(__file__).resolve().parent


class RandomRecording(unittest.TestCase):
    def setUp(self):
        self.start, self.startup, self.session, self.hall = moving_session()
        self.addCleanup(self.session.close)
        self.combat = self.startup.world.combat

    def enable(self):
        self.core = self.combat.enable_kits(seed=7)
        return self.core

    def recall(self):
        self.assertEqual(self.core.command(11, 'common10000', None), 'started')

    def value(self):
        return self.start.snapshot(self.session)

    def test_flag_off_has_no_random_record_and_keeps_plain_serialization(self):
        before = self.value()
        self.assertNotIn('kit_random', before['combat'])
        json.dumps(before)
        self.assertEqual(before, self.value())

    def test_supported_cast_records_seed_without_consuming_rng_or_live_sets(self):
        self.enable()
        json.dumps(self.value())
        self.recall()
        pending = self.combat.heroes[11].spell_detail[10000][3]
        self.assertIsInstance(pending, set)
        before = pending.copy()
        first = json.loads(json.dumps(self.value()))
        second = json.loads(json.dumps(self.value()))
        self.assertEqual(first, second)
        self.assertEqual(first['combat']['kit_random'], dict(seed=7, draws=0,
            policy='replacement-server integer seed; original seed unknown'))
        self.assertEqual((self.core.random.draws, pending), (0, before))
        self.assertIs(self.combat.heroes[11].spell_detail[10000][3], pending)

    def test_pending_cast_ids_are_deterministic_in_snapshot_only(self):
        self.enable()
        self.recall()
        hero = self.combat.heroes[11]
        self.core.statistic_cast(hero, Spell(10000, 'common10000', 1001, caster_guid=11))
        self.core.statistic_cast(hero, Spell(10000, 'common10000', 999, caster_guid=11))
        pending = hero.spell_detail[10000][3]
        snapshot = next(h for h in self.combat.snapshot()['heroes'] if h['guid'] == 11)
        self.assertEqual(snapshot['spell_detail'][10000][3], sorted(pending))
        snapshot['spell_detail'][10000][3].clear()
        self.assertEqual(len(pending), 3)

    def test_source_silence_effect_serializes_without_mutating_its_live_set(self):
        self.enable()
        self.recall()
        hero = self.combat.heroes[11]
        self.core.add_buff(hero, 1011064, Spell(100121, 'spl2', 1000, caster_guid=11), 1000)
        effects = hero.active_combat_effects
        self.assertEqual(effects, {'silence'})
        snapshot = json.loads(json.dumps(self.value()))
        row = next(h for h in snapshot['combat']['heroes'] if h['guid'] == 11)
        self.assertEqual(row['active_combat_effects'], ['silence'])
        self.assertIs(hero.active_combat_effects, effects)

    def test_real_slow_buff_mutex_serializes_without_mutating_live_modifiers(self):
        self.enable()
        self.recall()
        hero = self.combat.heroes[11]
        self.core.add_buff(hero, 1010041101, Spell(100121, 'spl2', 1000, caster_guid=11), 0)
        mod = hero.attributes.mods['speed']
        before = dict((key, list(values)) for key, values in mod.mutex.items())
        value = json.loads(json.dumps(self.value()))
        row = next(h for h in value['combat']['heroes'] if h['guid'] == 11)
        self.assertEqual(row['attributes']['mods']['speed']['mutex'], [
            dict(key=['speed_reduce_mutex', 'pctr'], values=before['speed_reduce_mutex', 'pctr'])])
        self.assertEqual(mod.mutex, before)
        self.assertTrue(all(isinstance(key, tuple) for key in mod.mutex))

    def test_gateway_progress_save_and_disconnect_keep_final_seed_and_draws(self):
        self.enable()
        self.recall()
        rng = self.core.random
        self.core.add_buff(self.combat.heroes[11], 1010041101,
            Spell(100121, 'spl2', 1000, caster_guid=11), 0)
        rng.uniform(0, 1)
        private = HERE / 'private'
        private.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=private) as folder, patch('server.dev_gateway.capture.print'):
            writer = EvidenceWriter(Path(folder))
            def emit(name, **values):
                event = dict(event=name, **values)
                writer.event(event)
                return event
            gateway = CombatGateway('127.0.0.1', 0, self.hall, emit, writer.save, stage='move')
            gateway.sessions.current = self.session
            gateway.send = lambda name, frame: None
            try:
                with patch('server.combat_gateway.gateway.time.monotonic_ns', return_value=66_000_000), \
                        patch('server.combat_gateway.gateway.time.monotonic', return_value=.066):
                    gateway.update_gameplay()
                rng.uniform(0, 1)
                gateway.disconnect('test-recording')
            finally:
                writer.close()
            rows = [json.loads(line) for line in (Path(folder) / 'events.jsonl').read_text().splitlines()]
            progress = next(row for row in rows if row['event'] == 'gameplay_frame_progress')
            final = json.loads((Path(folder) / 'gameplay.json').read_text())
            self.assertEqual(progress['combat']['kit_random']['draws'], 1)
            self.assertEqual(final['combat']['kit_random']['draws'], 2)
            self.assertEqual(final['combat']['kit_random']['seed'], 7)
            self.assertEqual(rng.draws, 2)
            self.assertIsNone(gateway.sessions.current)

    def test_saved_values_remain_usable_after_match_teardown(self):
        self.enable()
        self.recall()
        snapshot = json.loads(json.dumps(self.value()))
        self.combat.close()
        self.assertEqual(snapshot['combat']['kit_random']['seed'], 7)
        self.assertEqual(snapshot['combat']['kit_random']['draws'], 0)
        self.assertTrue(snapshot['combat']['heroes'])


if __name__ == '__main__':
    unittest.main()
