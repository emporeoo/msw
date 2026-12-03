"""Source parallel ownership and cached charge mechanics; no real kit promotion."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class ParallelCache(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.hero.spell_lv_dict['spl2'] = 1
        self.calls = []
        def start(spell):
            self.calls.append(('start', spell.spell_id, spell.parallel_type))
            name = 'return' if spell.spell_id == 10000 else 'magic2'
            self.assertTrue(self.core.animations.play(self.hero, spell, name))
            spell.spell_anim_name = name
        module = SimpleNamespace(core=self.core, SpellStart=start,
            SpellMainCast=lambda spell: self.calls.append(('main', spell.spell_id, spell.parallel_type)),
            SpellEnd=lambda spell: self.calls.append(('end', spell.spell_id, spell.parallel_type)))
        self.core.modules['common_town_portal'] = module
        self.patch1 = patch.dict(kit_core.SPELLS[10000], spell_type=2, cooldown=0,
                                 casting_immune_effect=0, is_charge=False)
        self.patch2 = patch.dict(kit_core.SPELLS[100121], code='common_town_portal',
            parallel=True, is_charge=False, casting_immune_effect=0, cooldown=0, cost_value=0)
        self.patch1.start()
        self.patch2.start()

    def tearDown(self):
        self.combat.close()
        self.patch2.stop()
        self.patch1.stop()

    def foreground(self):
        self.assertEqual(self.core.command(11, 'common10000', None), 'started')
        return self.kit.cur_spell

    def parallel(self, **flags):
        with patch.dict(kit_core.SPELLS[100121], **flags):
            self.assertEqual(self.core.command(11, 'spl2', None), 'started')
        return self.kit.parallel_spell or self.kit.cur_spell

    def tick(self, now):
        self.combat.tick = now
        self.core.advance(now)

    def test_normal_parallel_has_separate_owner_and_animation(self):
        first = self.foreground()
        second = self.parallel()
        self.assertIs(self.kit.cur_spell, first)
        self.assertIs(self.kit.parallel_spell, second)
        self.assertEqual(second.parallel_type, kit_core.E['EParallelType']['NORMAL'])
        self.assertIsNot(self.core.animations.control(self.hero, first), self.core.animations.control(self.hero, second))
        self.core.end(11, spell=second)
        self.assertIs(self.kit.cur_spell, first)
        self.assertIsNone(self.kit.parallel_spell)
        self.assertEqual(self.core.animations.control(self.hero, first).name, 'return')

    def test_normal_foreground_completion_promotes_parallel_with_its_clock_and_events(self):
        first = self.foreground()
        second = self.parallel()
        self.tick(100)
        control = self.core.animations.control(self.hero, second)
        self.core.animations.register(self.hero, second, 'magic2', 'break', lambda *args: None)
        saved_events = control.events
        self.core.end(11, spell=first)
        self.assertIs(self.kit.cur_spell, second)
        self.assertIsNone(self.kit.parallel_spell)
        self.assertEqual(second.parallel_type, 0)
        self.assertIs(self.core.animations.control(self.hero, second), control)
        self.assertIs(control.events, saved_events)
        self.assertEqual(control.time, 100)
        promote = next(args for name, args in events(self.combat) if name == 'NotifyPromoteParallelSpell')
        self.assertEqual(promote[1:4], [second.guid, 100121, True])

    def test_abnormal_break_does_not_promote_unforced_parallel(self):
        first = self.foreground()
        second = self.parallel()
        self.core.end(11, kit_core.BREAK['ABNORMAL'], spell=first)
        self.assertIsNone(self.kit.cur_spell)
        self.assertIs(self.kit.parallel_spell, second)
        self.assertTrue(self.core.active(11))

    def test_exchange_parallel_swaps_owners_and_original_control(self):
        first = self.foreground()
        original_control = self.core.animations.control(self.hero, first)
        self.parallel(is_exchange_parappel=True)
        second = self.kit.cur_spell
        self.assertIsNot(second, first)
        self.assertEqual(second.parallel_type, kit_core.E['EParallelType']['SWITCH'])
        self.assertIs(self.kit.parallel_spell, first)
        self.assertIs(self.core.animations.control(self.hero, first), original_control)
        self.core.end(11)
        self.assertIs(self.kit.cur_spell, first)
        self.assertEqual(first.parallel_type, 0)

    def test_failed_switch_restores_foreground_owner_and_its_animation(self):
        first = self.foreground()
        control = self.core.animations.control(self.hero, first)
        self.core.subscribe(self.kit, 'ON_CAST_SPELL', 'fail',
            lambda **args: (_ for _ in ()).throw(UnsupportedCombat('cast coverage')))
        with patch.dict(kit_core.SPELLS[100121], is_exchange_parappel=True):
            with self.assertRaisesRegex(UnsupportedCombat, 'cast coverage'):
                self.core.command(11, 'spl2', None)
        self.assertIs(self.kit.cur_spell, first)
        self.assertIsNone(self.kit.parallel_spell)
        self.assertEqual(first.parallel_type, 0)
        self.assertIs(self.core.animations.control(self.hero, first), control)

    def test_parallel_death_ends_both_owners_and_cleans_animations(self):
        first = self.foreground()
        second = self.parallel()
        self.core.died(11)
        self.assertEqual((first.status, second.status), (0, 0))
        self.assertIsNone(self.kit.cur_spell)
        self.assertIsNone(self.kit.parallel_spell)
        self.assertTrue(all(control.name is None for control in self.core.animations.controls.values()))
        self.assertEqual([sid for name, sid, mode in self.calls if name == 'end'], [10000, 100121])

    def test_fast_owner_does_not_replace_foreground_or_end_its_animation(self):
        first = self.foreground()
        fast = kit_core.Spell(100121, 'spl2', self.combat.guids.allocate(), caster_guid=11,
            parallel_type=kit_core.E['EParallelType']['FAST'])
        module = SimpleNamespace(core=self.core, SpellStart=lambda spell: None,
                                 SpellEnd=lambda spell: self.calls.append(('fast-end', spell.status)))
        fast.spell_module = module
        with patch.dict(kit_core.SPELLS[100121], anim_name=None):
            self.core._start(self.hero, self.kit, fast)
        self.assertEqual(fast.status, 0)
        self.assertIs(self.kit.cur_spell, first)
        self.assertEqual(self.core.animations.control(self.hero, first).name, 'return')

    def test_charge_release_routes_to_parallel_precast(self):
        first = self.foreground()
        with patch.dict(kit_core.SPELLS[100121], is_charge=True, charge_time=1000):
            self.assertEqual(self.core.command(11, 'spl2', None, charge_type=1), 'started')
            second = self.kit.parallel_spell
            self.assertEqual(second.status, 1)
            self.core.lifecycle.exchange(11, kit_core.E['EParallelType']['SWITCH'])
            self.assertIs(self.kit.cur_spell, second)
            self.assertEqual(self.core.command(11, 'spl2', None), 'main_cast')
            self.assertEqual(second.status, 2)
        self.assertEqual(first.status, 2)

    def test_cached_precast_starts_after_foreground_ends_and_preserves_offset(self):
        first = self.foreground()
        with patch.dict(kit_core.SPELLS[100121], parallel=False, is_charge=True, charge_time=1000):
            self.tick(100)
            self.assertEqual(self.core.command(11, 'spl2', None, charge_type=1), 'cached_charge')
            self.assertIs(self.kit.cur_spell, first)
            self.core.end(11)
            self.tick(300)
            current = self.kit.cur_spell
            self.assertEqual(current.spell_id, 100121)
            self.assertEqual(current.status, 1)
            offset = [args for name, args in events(self.combat) if name == 'NotifySpellChannelOffset'][-1]
            self.assertEqual(offset[2], 200)
            self.assertFalse(self.core.command_caches)

    def test_cached_release_starts_pre_and_main_in_source_order(self):
        self.foreground()
        with patch.dict(kit_core.SPELLS[100121], parallel=False, is_charge=True, charge_time=1000):
            self.assertEqual(self.core.command(11, 'spl2', None, charge_type=1), 'cached_charge')
            self.assertEqual(self.core.command(11, 'spl2', None), 'cached_charge')
            self.core.end(11)
            self.tick(100)
            self.assertEqual(self.kit.cur_spell.status, 2)
            self.assertEqual([name for name, sid, mode in self.calls if sid == 100121], ['start', 'main'])

    def test_cached_cancel_and_death_remove_pending_command(self):
        self.foreground()
        with patch.dict(kit_core.SPELLS[100121], parallel=False, is_charge=True):
            self.core.command(11, 'spl2', None, charge_type=1)
            self.core.command(11, 'spl2', None, charge_type=2)
            self.assertFalse(self.core.command_caches)
            self.core.command(11, 'spl2', None, charge_type=1)
            self.core.died(11)
            self.assertFalse(self.core.command_caches)

    def test_close_clears_retained_cast_owners_without_callback_continuation(self):
        first = self.foreground()
        second = self.parallel()
        self.core.close()
        self.assertIsNone(self.kit.cur_spell)
        self.assertIsNone(self.kit.parallel_spell)
        self.assertEqual((first.status, second.status), (0, 0))


if __name__ == '__main__':
    unittest.main()
