"""Clock-backed SpellEnd cooldown reentry, offline lifecycle fixtures only."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class AnimationBreakCooldown(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.spell = kit_core.Spell(100111, 'spl1', 999, caster_guid=11)
        self.spell.status = kit_core.E['ESpellCastStatus']['MAIN_CAST']
        self.hero.status = kit_core.STATUS['SPELL']
        self.kit.cur_spell = self.spell
        self.core._play_main_animation(self.hero, self.spell)
        self.patch = patch.dict(kit_core.SPELLS[100111], break_event='break', break_cd=2000)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.combat.close()

    def advance(self, tick):
        self.combat.tick = tick
        self.core.advance(tick)

    def test_early_break_sets_cd_after_status_none_before_end_notify(self):
        self.advance(200)
        observed = []
        self.core.subscribe(self.kit, 'ON_SPELL_ENTER_CD', 'cd',
            lambda **kw: observed.append((self.spell.status, self.kit.cur_spell is self.spell, kw['event_cooldown'])))
        mark = len(self.combat.events)
        self.core.end(11, kit_core.BREAK['MOVE'])
        self.assertEqual(observed, [(0, True, 2000)])
        self.assertEqual((self.kit.cooldown_starts[100111], self.kit.cooldowns[100111]), (200, 2200))
        names = [name for name, _ in events(self.combat, mark)]
        self.assertLess(names.index('NotifyUISpellCooldown'), names.index('NotifySpellEnd'))
        self.assertIsNone(self.kit.cur_spell)
        self.assertIsNone(self.core.animations.passed(self.hero, self.spell, 'magic1'))

    def test_break_at_event_time_or_after_does_not_restart_cd(self):
        for tick in (501, 700):
            with self.subTest(tick=tick):
                self.spell.status = kit_core.E['ESpellCastStatus']['MAIN_CAST']
                self.kit.cur_spell = self.spell
                self.hero.status = kit_core.STATUS['SPELL']
                self.combat.tick = 0
                self.core._play_main_animation(self.hero, self.spell)
                self.advance(tick)
                self.core.end(11, kit_core.BREAK['MOVE'])
                self.assertNotIn(100111, self.kit.cooldowns)

    def test_normal_end_never_restarts_break_cd(self):
        self.advance(1)
        self.core.end(11)
        self.assertNotIn(100111, self.kit.cooldowns)

    def test_missing_event_uses_source_zero_and_stopped_animation_skips(self):
        with patch.dict(kit_core.SPELLS[100111], break_event='missing'):
            self.core.end(11, kit_core.BREAK['MOVE'])
        self.assertNotIn(100111, self.kit.cooldowns)

    def test_rate_scaled_passed_time_drives_break_gate(self):
        self.core.animations.set_rate(self.hero, self.spell, 2)
        self.advance(300)
        self.core.end(11, kit_core.BREAK['MOVE'])
        self.assertNotIn(100111, self.kit.cooldowns)

    def test_break_cd_uses_existing_reduce_attributes_and_hook(self):
        self.core.attributes.modify(self.hero, 'cd_reduce', 'val', .25)
        self.core.subscribe(self.kit, 'ON_SPELL_ENTER_CD', 'reduce',
            lambda event_reduce_list, **_: event_reduce_list.append(100))
        self.advance(100)
        self.core.end(11, kit_core.BREAK['MOVE'])
        self.assertEqual(self.kit.cooldowns[100111], 1500)

    def test_invalid_break_cd_refuses_before_local_end_state(self):
        with patch.dict(kit_core.SPELLS[100111], break_cd=float('nan')):
            before = self.spell.status, self.hero.status, len(self.combat.events)
            with self.assertRaises(UnsupportedCombat):
                self.core.end(11, kit_core.BREAK['MOVE'])
            self.assertEqual((self.spell.status, self.hero.status, len(self.combat.events)), before)

    def test_end_hook_new_cast_has_its_own_surviving_animation(self):
        created = []
        def restart(**_):
            self.core.unsubscribe(self.kit, 'ON_SPELL_END', 'restart')
            self.assertEqual(self.core.command(11, 'common10000', None), 'started')
            created.append(self.kit.cur_spell)
        self.core.subscribe(self.kit, 'ON_SPELL_END', 'restart', restart)
        self.advance(100)
        self.core.end(11, kit_core.BREAK['MOVE'])
        self.assertIs(self.kit.cur_spell, created[0])
        self.assertEqual(self.core.animations.passed(self.hero, created[0], 'return'), 0)


if __name__ == '__main__':
    unittest.main()
