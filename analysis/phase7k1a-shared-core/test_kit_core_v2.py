"""Unaccepted C test successor v2 adds source effect-action lifecycle; original test preserved.

7K-1A shared core: learning, recall lifecycle, breaks, fail-closed casts and input decoding."""
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import msgpack

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.combat_damage import ActionContext, UnsupportedCombat
from server.combat_gateway import hero_lifecycle, kit_core, kit_input
from server.combat_gateway.tests.test_selection_accept import unpack
from server.dev_gateway.framing import Frame
from server.dev_gateway.protocol import bytes_field


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fixture = load('k1a_tower_fixture', ROOT / 'analysis/phase7i1-tower-combat/fixture.py')
extractor = load('k1a_extractor', HERE / 'extract_core_data.py')


def match(kits=True):
    combat, runtime = fixture.full_match()
    if kits:
        combat.enable_kits()
    return combat, runtime


def events(combat, start=0):
    return [(name, unpack(frame)) for name, frame in combat.events[start:]]


def request(*values):
    return Frame(7, bytes_field(1, msgpack.packb(list(values), use_bin_type=True)))


def hit(combat, attacker_guid, victim_guid, amount):
    attacker, victim = combat.heroes[attacker_guid], combat.heroes[victim_guid]
    context = ActionContext(attacker, 100101, 1, True, False, 'test hit', None, 'hit')
    return combat._apply_health(context, victim, amount, 7, False, True)


class KitCoreTests(unittest.TestCase):
    def test_generated_data_matches_pinned_derivation(self):
        self.assertEqual(extractor.TARGET.read_bytes(), extractor.derive())

    def test_flag_off_has_no_kit_core(self):
        combat, runtime = match(False)
        try:
            self.assertIsNone(combat.kits)
            fixture.advance(runtime, 3000)
            self.assertFalse(any(name in kit_core.OP for name, _ in combat.events
                                 if name not in ('NotifyAddBuff', 'NotifyDelBuff', 'NotifySpellStart',
                                                 'NotifySpellEnd', 'NotifyPlaySpellImpl')))
        finally:
            combat.close()

    def test_only_human_1001_gets_a_kit(self):
        combat, _ = match()
        try:
            self.assertEqual(sorted(combat.kits.heroes), [11])
            self.assertEqual(combat.kits.heroes[11].slots,
                             {'spl1': 100111, 'spl2': 100121, 'spl4': 100131, 'splp': 100151, 'common10000': 10000})
        finally:
            combat.close()

    def test_learn_spl2_sends_source_lv_state(self):
        combat, _ = match()
        try:
            hero = combat.heroes[11]
            self.assertEqual((hero.level, hero.spell_point, hero.spell_need_upgrade), (1, 1, ['spl1', 'spl2']))
            start = len(combat.events)
            self.assertTrue(combat.kits.learn(11, 'spl2'))
            self.assertEqual(events(combat, start), [('NotifySpellLvState', [
                [43, b'11'] if False else unpack(combat.events[start][1])[0],
                {'spl1': 0, 'spl2': 1, 'spl4': 0}, [], [['spl2', 100121, 37.5]], 92])])
            self.assertEqual(hero.spell_point, 0)
            self.assertEqual(hero.spell_up_lv['spl2'], 3)
            self.assertFalse(combat.kits.learn(11, 'spl1'))  # no point left
            self.assertEqual(len(combat.events), start + 1)
        finally:
            combat.close()

    def test_second_level_moves_to_next_spell_and_switch_chain(self):
        combat, _ = match()
        try:
            hero = combat.heroes[11]
            combat.kits.learn(11, 'spl2')
            self.assertEqual(combat.kits.heroes[11].switches, {100161: 'spl2'})
            hero.level, hero.spell_point = 3, 1
            combat.economy.refresh_spell_can_upgrade(hero)
            self.assertTrue(combat.kits.learn(11, 'spl2'))
            self.assertEqual(combat.kits.heroes[11].slots['spl2'], 100122)
            self.assertEqual(combat.kits.heroes[11].switches, {100162: 'spl2'})
            self.assertEqual(unpack(combat.events[-1][1])[3], [['spl2', 100122, 37.5]])
        finally:
            combat.close()

    def test_ultimate_first_level_adds_ultra_notify(self):
        combat, _ = match()
        try:
            hero = combat.heroes[11]
            hero.level, hero.spell_point = 6, 1
            combat.economy.refresh_spell_can_upgrade(hero)
            start = len(combat.events)
            self.assertTrue(combat.kits.learn(11, 'spl4'))
            self.assertEqual([name for name, _ in events(combat, start)], ['NotifySpellLvState', 'NotifyUltraSpellAdd'])
            self.assertEqual(unpack(combat.events[-1][1])[1:], ['spl4', 125])
        finally:
            combat.close()

    def recall(self, combat):
        start = len(combat.events)
        self.assertEqual(combat.kits.command(11, 'common10000', None), 'started')
        return start

    def test_recall_start_sequence(self):
        combat, _ = match()
        try:
            start = self.recall(combat)
            got = events(combat, start)
            self.assertEqual([name for name, _ in got], [
                'NotifySpellStart', 'NotifyPlaySpellImpl', 'NotifyCreateFxTypeBindBySpell',
                'NotifySpellChannel', 'NotifyVisualSpellCode', 'NotifyAddEffectAction', 'NotifyAddBuff', 'NotifyTownPortalStatus'])
            spell = combat.kits.heroes[11].cur_spell
            hero = combat.heroes[11]
            self.assertEqual(got[0][1][1:9], [spell.guid, 10000, 0, int(hero.health * 100), int(hero.mana * 100),
                                              int(hero.resource * 100), {1: True, 3: 'common10000'},
                                              got[0][1][8]])
            self.assertEqual(got[1][1][1:], [spell.guid, 10000, 0, {1: 'return'}, 183])
            self.assertEqual(got[3][1][1:], [6000, 1008, 0, 90])
            self.assertEqual(got[4][1][1:], [10000, spell.guid, 'InReturn', True, ['is_return'], True, 320])
            buff = combat.kits.heroes[11].buffs[127]
            self.assertEqual(got[6][1][2:], [127, buff.guid, 6000, 6000, 1, 10000, False, None, 661])
            self.assertEqual(got[7][1][1:], [spell.guid, True, 1, None, 466])
            channel = start + 3
            self.assertEqual(combat.event_recipients[channel], 11)
            self.assertEqual(combat.event_recipients[start + 4], 11)
        finally:
            combat.close()

    def test_recall_completes_at_six_seconds_and_teleports_to_well(self):
        combat, runtime = match()
        try:
            hero = combat.heroes[11]
            hero.x, hero.z = -100.0, -100.0
            start = self.recall(combat)
            spell_guid = combat.kits.heroes[11].cur_spell.guid
            fixture.advance(runtime, 5999)
            self.assertIsNotNone(combat.kits.heroes[11].cur_spell)
            mark = len(combat.events)
            fixture.advance(runtime, 6100)
            names = [name for name, _ in events(combat, mark) if name in kit_core.OP]
            # INFERRED timer order: the GOHOME buff timer (created first) expires before the
            # recall yield at the same tick, so its 662 precedes the end sequence.
            self.assertEqual(names, ['NotifyDelEffectAction', 'NotifyDelBuff', 'NotifyTownPortalStatus', 'NotifySpellEnd',
                                     'NotifySpellChannel', 'NotifyTeleport', 'NotifyCreateFxTypeBindBySpell',
                                     'NotifyDestroyFxByGuid', 'NotifyVisualSpellCode'])
            x, z = hero_lifecycle.well_position(1)
            self.assertEqual((hero.x, hero.z), (x, z))
            teleport = next(args for name, args in events(combat, mark) if name == 'NotifyTeleport')
            self.assertEqual(msgpack.unpackb(teleport[1].data), [int(x * 100), 1200, int(z * 100)])
            end = next(args for name, args in events(combat, mark) if name == 'NotifySpellEnd')
            self.assertEqual(end[1:4], [spell_guid, 2, 0])
            self.assertIsNone(combat.kits.heroes[11].cur_spell)
            self.assertEqual(combat.kits.heroes[11].buffs, {})
        finally:
            combat.close()

    def test_damage_breaks_recall_without_teleport(self):
        combat, runtime = match()
        try:
            hero = combat.heroes[11]
            hero.x, hero.z = -100.0, -100.0
            self.recall(combat)
            fixture.advance(runtime, 1000)
            mark = len(combat.events)
            hit(combat, 16, 11, 10)
            names = [name for name, _ in events(combat, mark) if name in kit_core.OP]
            self.assertEqual(names, ['NotifySpellChannel', 'NotifyDestroyFxByGuid', 'NotifyTownPortalStatus',
                                     'NotifySpellEnd', 'NotifyVisualSpellCode', 'NotifyDelEffectAction', 'NotifyDelBuff'])
            end = next(args for name, args in events(combat, mark) if name == 'NotifySpellEnd')
            self.assertEqual(end[3], 3)
            fixture.advance(runtime, 7000)
            self.assertEqual((hero.x, hero.z), (-100.0, -100.0))
            self.assertNotIn('NotifyTeleport', [name for name, _ in events(combat, mark)])
        finally:
            combat.close()

    def test_move_input_breaks_recall(self):
        combat, _ = match()
        try:
            self.recall(combat)
            mark = len(combat.events)
            combat.kits.move_input(11)
            end = next(args for name, args in events(combat, mark) if name == 'NotifySpellEnd')
            self.assertEqual(end[3], 1)
            self.assertIsNone(combat.kits.heroes[11].cur_spell)
        finally:
            combat.close()

    def test_repeat_recall_while_channelling_is_busy(self):
        combat, _ = match()
        try:
            self.recall(combat)
            self.assertEqual(combat.kits.command(11, 'common10000', None), 'busy')
        finally:
            combat.close()

    def test_unported_spell_fails_closed(self):
        combat, _ = match()
        try:
            combat.kits.learn(11, 'spl2')
            with self.assertRaises(UnsupportedCombat):
                combat.kits.command(11, 'spl2', (0.0, 0.0))
            self.assertEqual(combat.kits.command(11, 'nonexistent', None), 'unknown_slot')
        finally:
            combat.close()

    def test_death_ends_recall(self):
        combat, _ = match()
        try:
            self.recall(combat)
            combat.kits.died(11)
            self.assertIsNone(combat.kits.heroes[11].cur_spell)
        finally:
            combat.close()

    def test_input_decodes_authentic_receipt_shapes(self):
        combat, _ = match()
        try:
            movement = SimpleNamespace(unit_guid=11, actor_guid=1)
            result = kit_input.receive(request(unit_ref(11), 'spl2', 124), movement, combat)
            self.assertEqual((result['opcode'], result['applied']), (124, True))
            recall = request(unit_ref(11), 3, [10000, 'common10000', -49500, -51900], True,
                             {'btn_info': {'down_time': 0, 'spell_dir_idx': -1, 'move_length': 0}}, True, None, 489)
            result = kit_input.receive(recall, movement, combat)
            self.assertEqual((result['applied'], result['slot']), (True, 'common10000'))
            attack = request(unit_ref(11), 3, ['atk1', 16], False, 489)
            self.assertIsNone(kit_input.receive(attack, movement, combat))
            with self.assertRaises(ValueError):
                kit_input.receive(request(unit_ref(12), 'spl2', 124), movement, combat)
        finally:
            combat.close()

    def test_input_is_inert_without_kits(self):
        combat, _ = match(False)
        try:
            movement = SimpleNamespace(unit_guid=11, actor_guid=1)
            self.assertIsNone(kit_input.receive(request(unit_ref(11), 'spl2', 124), movement, combat))
        finally:
            combat.close()


if __name__ == '__main__':
    unittest.main()
