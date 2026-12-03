"""Source module dispatch through actual recall, without new ability exposure."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import json

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, fixture
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.kit_core import GOHOME, PORTED_CODES
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_recall import Recall
import inspect_dispatch_order_impl2 as evidence


class CastDispatch(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = match()
        self.core = self.combat.kits
        self.kit, self.hero = self.core.heroes[11], self.combat.heroes[11]
        self.module = self.core.modules['common_town_portal']

    def tearDown(self):
        self.combat.close()

    def start(self):
        self.assertEqual(self.core.command(11, 'common10000', None), 'started')
        return self.kit.cur_spell

    def test_actual_recall_binds_module_and_runs_source_generator_to_completion(self):
        spell = self.start()
        self.assertIsInstance(spell.spell_module, Recall)
        tasks = list(self.core.coroutines.tasks.values())
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].func_name, 'SpellStart')
        self.assertTrue(self.core.coroutines.waiting(tasks[0]))
        fixture.advance(self.runtime, 5999)
        self.assertIs(self.kit.cur_spell, spell)
        fixture.advance(self.runtime, 6100)
        self.assertIsNone(self.kit.cur_spell)
        self.assertFalse(self.core.coroutines.tasks)
        self.assertFalse(any(self.kit.hooks.values()))
        self.assertNotIn(GOHOME, self.kit.buffs)

    def test_module_lookup_changes_cannot_orphan_an_active_cast(self):
        spell = self.start()
        self.core.modules.clear()
        self.core.move_input(11)
        self.assertIs(spell.spell_module, self.module)
        self.assertIsNone(self.kit.cur_spell)
        self.assertFalse(self.kit.hooks.get('ON_TAKE_DAMAGE'))
        self.assertFalse(self.kit.buffs)
        fixture.advance(self.runtime, 6100)
        self.assertFalse(self.core.coroutines.tasks)

    def test_missing_start_module_refuses_before_any_cast_mutation(self):
        before = self.combat.guids.next_guid, self.hero.mana, len(self.combat.events)
        for replacement in (None, object()):
            self.core.modules['common_town_portal'] = replacement
            with self.assertRaisesRegex(UnsupportedCombat, 'ported SpellStart'):
                self.core.command(11, 'common10000', None)
            self.assertEqual((self.combat.guids.next_guid, self.hero.mana, len(self.combat.events)), before)
            self.assertIsNone(self.kit.cur_spell)

    def test_source_recall_check_refuses_drive_or_server_model_height(self):
        seen = []
        self.core.event_subscribe(11, 'check', 'ON_SPELL_CHECK_FAILED', 0,
            lambda cb, target, args: seen.append(args['event_spell']))
        for field in ('drive_move', 'server_model_height'):
            setattr(self.hero, field, 1)
            before = self.combat.guids.next_guid, self.hero.mana, len(self.combat.events)
            self.assertEqual(self.core.command(11, 'common10000', None), 'spell_check_failed')
            self.assertEqual((self.combat.guids.next_guid, self.hero.mana, len(self.combat.events)), before)
            self.assertIsNone(self.kit.cur_spell)
            setattr(self.hero, field, 0)
        self.assertEqual([spell.spell_id for spell in seen], [10000, 10000])
        self.start()

    def test_source_end_callback_error_logs_then_publishes_completed_end(self):
        spell = self.start()
        seen, original = [], self.module.SpellEnd
        def broken(ended):
            original(ended)
            raise RuntimeError('ordinary module error')
        self.core.event_subscribe(11, 'end', 'ON_SPELL_END', 0,
            lambda cb, target, args: seen.append((args['event_spell'], self.kit.cur_spell)))
        with patch.object(self.module, 'SpellEnd', broken):
            with self.assertLogs('server.combat_gateway.kit_core', level='ERROR'):
                self.core.end(11)
        self.assertEqual(seen, [(spell, None)])

    def test_module_coverage_refusal_never_becomes_successful_end(self):
        self.start()
        seen = []
        self.core.event_subscribe(11, 'end', 'ON_SPELL_END', 0,
            lambda *args: seen.append(True))
        with patch.object(self.module, 'SpellEnd', side_effect=UnsupportedCombat('module coverage')):
            with self.assertRaisesRegex(UnsupportedCombat, 'module coverage'):
                self.core.end(11)
        self.assertFalse(seen)
        self.assertIsNone(self.kit.cur_spell)

    def test_death_and_teardown_remove_live_callbacks_and_coroutine_handles(self):
        self.start()
        self.hero.is_dead = True
        self.core.died(11)
        self.assertIsNone(self.kit.cur_spell)
        self.assertFalse(self.kit.buffs)
        self.assertFalse(self.kit.hooks.get('ON_TAKE_DAMAGE'))
        self.core.close()
        self.assertFalse(self.core.coroutines.tasks)
        self.assertFalse(self.core.timers)

    def test_dispatch_does_not_expand_the_ported_module_allowlist(self):
        self.assertEqual(PORTED_CODES, {'common_town_portal'})
        self.core.learn(11, 'spl2')
        with self.assertRaises(UnsupportedCombat):
            self.core.command(11, 'spl2', None)

    def test_source_dispatch_and_observer_order_record_regenerates(self):
        self.assertEqual(evidence.derive(), json.loads(evidence.TARGET.read_text()))

    def test_foreign_match_module_refuses_before_mutating_either_match(self):
        other, _ = match()
        try:
            spell = Spell(10000, 'common10000', 999, caster_guid=11,
                          spell_module=other.kits.modules['common_town_portal'])
            before = (self.core.snapshot(), other.kits.snapshot(),
                      len(self.combat.events), len(other.events))
            with self.assertRaisesRegex(UnsupportedCombat, 'foreign spell module'):
                self.core._start(self.hero, self.kit, spell)
            self.assertEqual((self.core.snapshot(), other.kits.snapshot(),
                              len(self.combat.events), len(other.events)), before)
        finally:
            other.close()


if __name__ == '__main__':
    unittest.main()
