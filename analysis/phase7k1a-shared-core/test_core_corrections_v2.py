"""Source and live-run3 regressions for the incomplete checkpoint C implementation."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match, events, fixture
from server.combat_gateway import kit_core, kit_damage
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.kit_selection import SelectionIndex, HOSTILE


class CoreCorrections(unittest.TestCase):
    def test_cooldown_hook_reduction_and_private_notification(self):
        combat, runtime = match()
        try:
            core = combat.kits
            kit = core.heroes[11]
            core.learn(11, 'spl2')
            def reduce(event_spell_id, event_cooldown, event_reduce_list):
                self.assertEqual((event_spell_id, event_cooldown), (100121, 6000))
                event_reduce_list.append(750)
            core.subscribe(kit, 'ON_SPELL_ENTER_CD', 'reduce', reduce)
            start = len(combat.events)
            self.assertEqual(core.start_cooldown(11, 100121), 5250)
            got = events(combat, start)
            self.assertEqual(got[0][0], 'NotifyUISpellCooldown')
            self.assertEqual(got[0][1][1:], [100121, 'spl2', 5250, 88])
            self.assertEqual(combat.event_recipients[start], 11)
            self.assertNotIn(start, combat.event_factions)
            self.assertEqual(kit.cooldowns[100121], combat.tick + 5250)
        finally:
            combat.close()

    def test_ultimate_cooldown_faction_then_private_and_zero_cd(self):
        combat, _ = match()
        try:
            core = combat.kits
            start = len(combat.events)
            core.start_cooldown(11, 100131, cooldown=0)
            self.assertEqual(len(combat.events) - start, 2)
            self.assertEqual(combat.event_factions[start], 1)
            self.assertEqual(combat.event_recipients[start + 1], 11)
            self.assertEqual(events(combat, start)[0][1][1:], [100131, 'spl4', 0, 88])
        finally:
            combat.close()

    def test_recall_effect_is_removed_on_completion_and_interruption(self):
        for interrupted in (False, True):
            combat, runtime = match()
            try:
                core = combat.kits
                start = len(combat.events)
                core.command(11, 'common10000', None)
                if interrupted:
                    core.move_input(11)
                else:
                    fixture.advance(runtime, 6100)
                got = events(combat, start)
                added = next(args for name, args in got if name == 'NotifyAddEffectAction')
                self.assertEqual(added[1:6], ['gohome', 6000, 6000, False, None])
                deleted = next(args for name, args in got if name == 'NotifyDelEffectAction')
                self.assertEqual(deleted[1], 'gohome')
                names = [name for name, _ in got]
                self.assertLess(names.index('NotifyDelEffectAction'), names.index('NotifyDelBuff'))
                fx = next(args for name, args in got if name == 'NotifyDestroyFxByGuid')
                self.assertIs(fx[1], False)
                self.assertEqual(core.heroes[11].buffs, {})
            finally:
                combat.close()

    def test_damage_callbacks_refused_before_health_or_events_change(self):
        combat, _ = match()
        try:
            core = combat.kits
            caster, victim = combat.heroes[11], combat.heroes[16]
            spell = kit_core.Spell(100121, 'spl2', combat.guids.allocate())
            damage = kit_damage.KitDamage(core)
            # ON_MAKE_DAMAGE is now a post-resolution observer (see
            # test_damage_review_sol3_v2.py); the pre-calculation events stay fail-closed.
            for event in ('ON_CAL_HEALTH', 'ON_CALC_DAMAGE_REDUCE', 'ON_CURE_CRIT',
                          'ON_BEFORE_TAKE_DAMAGE', 'ON_TAKE_CRIT'):
                core.subscribe(core.heroes[11], event, 'test', lambda **_: self.fail('unported hook ran'))
                before = victim.health, len(combat.events)
                with self.assertRaises(UnsupportedCombat):
                    damage.deal_damage(kit_core.SPELLS[100121]['damage'][0], caster, spell, [victim])
                self.assertEqual((victim.health, len(combat.events)), before)
                core.unsubscribe(core.heroes[11], event, 'test')
        finally:
            combat.close()

    def test_selection_rejects_off_root_and_incomplete_buildings(self):
        world = SelectionIndex()
        with self.assertRaises(UnsupportedCombat):
            world.aggregate('circle', 1000, 1000, 10, 0, 0, 1, HOSTILE)
        with self.assertRaises(UnsupportedCombat):
            world.aggregate('circle', 0, 0, 10, 0, 0, 1, HOSTILE)
        with self.assertRaises(UnsupportedCombat):
            world.add_building(123456, 1, 0, 0, 5.5)
        self.assertEqual(world.building_hash.entries, 0)
        row = next(iter(world.building_catalog.values()))
        args = row['id'], row['faction'], row['x'], row['z'], row['model_radius']
        world.add_building(*args)
        before = world.building_hash.entries
        with self.assertRaises(UnsupportedCombat):
            world.add_building(*args)
        self.assertEqual(world.building_hash.entries, before)


if __name__ == '__main__':
    unittest.main()
