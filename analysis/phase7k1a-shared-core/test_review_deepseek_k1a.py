"""Independent-review corrections to the DeepSeek 7K-1A statistics/assist/atk1 batches.

Each case pins one CONFIRMED finding in REVIEW_DEEPSEEK_K1A.md against the pinned
recovered source; none relaxes an inherited assertion.

- S1 ``damage_system.DoModifyHealth`` (:416-426) calls ``statisticTakeDamage`` only for a
  hero, building or boss victim; a soldier gets only the ``last_take_damage_tick`` stamp.
- S2 ``Buff.IsSpeedBuff`` (``buff.py:233``) returns the *first* ``speed`` row's value.
- S3 ``buff_system.py:172`` gates the take-buff statistic on the spell, not on an
  explicit ``caster_guid``.
- A1 ``ExtractAssistsInfo`` (``statistic_system.py:146-150``) applies
  ``assist_start_tick_time`` to the damage history as well as the enhance maps.
- W1-W3 ``SwitchSpell`` (``spell_system.py:164-226``) for ``atk1``: combo reset, the
  ``_WaitForCancelSwitch`` auto-return, and ``_spellSwitchBack`` without the reset flag.
- K1 ``Action_AddBuffByIndex`` reads ``spell.proto['buff_id'][index]``, a list, so the
  reachability guard must read list-valued ``buff_id`` rows too.
"""
import importlib.util
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parents[1] / 'server/combat_gateway/tests'))
import test_final_damage_impl2 as final
import test_kit_core_v2 as base
from test_kit_core_v2 import load, ROOT
from server.combat_gateway.combat_damage import MAKE_DAMAGE_EFFECT_DURATION, UnsupportedCombat
from server.combat_gateway.kit_core import BUFFS, SPELLS, Spell
from server.combat_gateway.kit_damage import KitDamage

fixture = load('review_deepseek_nonhero_fixture', ROOT / 'analysis/phase7j2-continuous-waves/fixture.py')


class SoldierTakeStatistics(unittest.TestCase):
    """S1: a soldier victim keeps no ``statisticTakeDamage`` state."""

    def setUp(self):
        self.combat, self.runtime = fixture.full_match()
        self.addCleanup(self.combat.close)
        self.combat.enable_kits(seed=17)
        self.damage = KitDamage(self.combat.kits)
        self.hero = self.combat.heroes[11]
        self.spell = Spell(100121, 'spl2', self.combat.guids.allocate())

    def soldier(self):
        waves = self.combat.waves
        waves.push_due(8000)
        event = next(event for queue in waves.queues for event in queue if event['faction'] == 2)
        return waves.create(event, 8000)

    def test_soldier_victim_gets_only_the_tick_stamp(self):
        soldier = self.soldier()
        self.combat.tick = 4321
        self.damage.deal_damage(dict(type=3, base=50), self.hero, self.spell, [soldier])
        self.assertEqual(soldier.last_take_damage_tick, 4321)
        for name in ('take_total_damage', 'take_hero_total_damage', 'take_damage_detail',
                     'take_damage_recent', 'be_attacked'):
            self.assertFalse(hasattr(soldier, name), name)
        # The make-damage side is unchanged: the hero still records the soldier hit.
        self.assertEqual(self.hero.make_damage_detail['T4'], 50)
        self.assertEqual(self.hero.make_total_damage, 50)

    def test_building_victim_still_records_take_statistics(self):
        target = self.combat.towers.target(24)
        self.combat.tick = 1234
        self.damage.deal_damage(dict(type=3, base=100), self.hero, self.spell, [target])
        self.assertEqual(target.be_attacked, {11: 1234})
        self.assertGreater(target.take_total_damage, 0)
        self.assertEqual(target.take_total_damage, self.hero.make_building_total_damage)
        self.assertEqual(len(target.take_damage_recent), 1)


class SpeedBuffAndTakeBuffGate(unittest.TestCase):
    def setUp(self):
        self.combat = final.combat_for([1001, 1001])
        self.addCleanup(self.combat.close)
        self.core = self.combat.enable_kits(seed=0)
        self.caster, self.target = self.combat.heroes[11], self.combat.heroes[12]
        self.spell = Spell(100121, 'spl2', 1000, caster_guid=11)

    def test_first_speed_row_decides_speed_down(self):
        # S2: a positive first ``speed`` row is a speed-up buff even if a later row is
        # negative; source returns the first value and stops.
        buff = type('Buff', (), dict(max_duration=1500))()
        proto = dict(attr=[{'id': 1012, 'value': 0.2}, {'id': 1012, 'value': -0.5}])
        self.core._statistic_make_buff(self.caster, self.target, buff, proto, self.spell)
        self.core._statistic_take_buff(self.target, self.caster, buff, proto)
        self.assertNotIn('speed_down', self.caster.control_time_detail)
        self.assertNotIn('speed_down', self.target.be_controlled_time_detail)
        self.assertEqual(self.core._speed_buff_value(proto), 0.2)
        self.assertEqual(self.core._speed_buff_value(BUFFS[1001116]), -0.3)
        self.assertEqual(self.core._speed_buff_value(dict(attr=[])), 0)

    def test_spell_without_explicit_owner_still_records_take_buff(self):
        # S3: the omitted owner is the internal self-buff convention, so ``spell.caster``
        # is the target itself and source records it in the friend map.
        spell = Spell(100121, 'spl2', 1001)
        self.core.add_buff(self.caster, 1011064, spell, 1000)
        self.assertEqual(self.caster.take_recent_friend_buff, {11: self.combat.tick})

    def test_buff_without_a_spell_records_no_take_buff(self):
        self.core.add_buff(self.target, 1011064, None, 1000)
        self.assertEqual((self.target.take_recent_friend_buff, self.target.take_recent_enemy_buff),
                         ({}, {}))


class AssistStartOverride(unittest.TestCase):
    """A1: the override bounds the damage history, not only the enhance maps."""

    def setUp(self):
        from server.combat_gateway.tests.test_phase7h1_hero_death import engine_fixture
        self.engine, self.runtime, _ = engine_fixture()
        self.attacker = self.engine.heroes[11]
        self.victim = self.engine.heroes[16]
        self.helper = self.engine.heroes[12]
        self.helper.faction = self.attacker.faction
        self.engine.tick = 100000

    def test_default_window_is_unchanged(self):
        self.victim.be_attacked[self.helper.guid] = self.engine.tick - MAKE_DAMAGE_EFFECT_DURATION
        assists, _ = self.engine._hero_reward_recipients(self.attacker, self.victim)
        self.assertEqual([hero.guid for hero in assists], [self.helper.guid])
        self.victim.be_attacked[self.helper.guid] = self.engine.tick - MAKE_DAMAGE_EFFECT_DURATION - 1
        assists, _ = self.engine._hero_reward_recipients(self.attacker, self.victim)
        self.assertEqual(assists, [])

    def test_override_filters_damage_history_too(self):
        self.victim.be_attacked[self.helper.guid] = self.engine.tick - 10
        self.victim.assist_start_tick_time = self.engine.tick - 5
        assists, _ = self.engine._hero_reward_recipients(self.attacker, self.victim)
        self.assertEqual(assists, [])
        self.victim.assist_start_tick_time = self.engine.tick - MAKE_DAMAGE_EFFECT_DURATION * 4
        self.victim.be_attacked[self.helper.guid] = self.engine.tick - MAKE_DAMAGE_EFFECT_DURATION * 2
        assists, _ = self.engine._hero_reward_recipients(self.attacker, self.victim)
        self.assertEqual([hero.guid for hero in assists], [self.helper.guid])


class AtkSwitchSource(unittest.TestCase):
    """W1-W3: ``SwitchSpell`` side effects on the Captain 100101 -> 100102 -> 100103 chain."""

    def setUp(self):
        self.combat, _ = base.match()
        self.addCleanup(self.combat.close)
        self.core = self.combat.enable_kits()
        self.hero = self.combat.heroes[11]
        self.switching = self.core.switching
        self.hero.current_atk1 = 100101

    def frames(self, start):
        return [frame for event, frame in self.combat.events[start:] if event == 'NotifyUISwitchSpell']

    def test_switch_zeroes_the_combo_state(self):
        self.combat.attacks.combo[11] = (self.combat.tick, 2)
        self.switching.switch_atk(11, 1)
        self.assertEqual(self.combat.attacks.combo[11], (0, 0))

    def test_cancel_switch_time_starts_the_source_auto_return(self):
        seen = []
        self.core.subscribe(self.core.heroes[11], 'ON_AUTO_SWITCH_BACK', 'x', lambda **kw: seen.append(kw))
        self.combat.tick = 1000
        self.switching.switch_atk(11, 1)
        self.assertEqual(self.hero.current_atk1, 100102)
        self.assertIn((11, 100102), self.switching.timers)
        self.combat.tick = 4999
        self.core.advance(self.combat.tick)
        self.assertEqual(self.hero.current_atk1, 100102)
        start = len(self.combat.events)
        self.combat.tick = 5000
        self.core.advance(self.combat.tick)
        # ``CancelSwitch`` returns to record[0] with ``is_use_cancel=False``.
        self.assertEqual(self.hero.current_atk1, 100101)
        self.assertNotIn((11, 'atk1'), self.switching.records)
        self.assertEqual(len(self.frames(start)), 1)
        self.assertEqual([row['event_pre_switch_id'] for row in seen], [100102])
        self.assertEqual(self.switching.timers, {})

    def test_manual_return_cancels_the_pending_auto_return(self):
        self.switching.switch_atk(11, 1)
        self.switching.switch_atk(11, -1)
        self.assertEqual(self.hero.current_atk1, 100101)
        self.assertEqual(self.switching.timers, {})
        self.combat.tick += 10000
        self.core.advance(self.combat.tick)
        self.assertEqual(self.hero.current_atk1, 100101)

    def test_switch_without_cancel_time_starts_no_timer(self):
        self.switching.switch_atk(11, 2)
        self.assertEqual(self.hero.current_atk1, 100103)
        self.assertEqual(self.switching.timers, {})

    def test_switch_back_without_reset_flag_reports_the_previous_cooldown(self):
        # ``start_cooldown`` resolves only learned QWER ids, so seed the shared key.
        self.core.heroes[11].cooldowns['atk'] = self.combat.tick + 700
        self.switching.switch_atk(11, 1)
        start = len(self.combat.events)
        self.switching.switch_atk(11, -1)
        from server.combat_gateway.hero_select import notify_frame
        from server.combat_gateway.building_entities import unit_ref
        from server.combat_gateway import kit_switching
        left = max(0, self.core.heroes[11].cooldowns.get('atk', 0) - self.combat.tick)
        self.assertEqual(self.frames(start), [notify_frame(unit_ref(11), 'atk1', 100101,
            self.core.spell_distance(11, 100101), 0, left, kit_switching.DATA['opcode'])])

    def test_switch_gcd_refuses_before_any_switch_state_changes(self):
        # Reviewer N1: the refusal must precede the combo/record/slot mutation.
        from unittest.mock import patch
        self.combat.attacks.combo[11] = (self.combat.tick, 2)
        start = len(self.combat.events)
        with patch.dict(SPELLS[100102], switch_gcd=500):
            with self.assertRaises(UnsupportedCombat):
                self.switching.switch_atk(11, 1)
        self.assertEqual(self.hero.current_atk1, 100101)
        self.assertEqual(self.switching.records, {})
        self.assertEqual(self.combat.attacks.combo[11], (self.combat.tick, 2))
        self.assertEqual(self.frames(start), [])

    def test_explicit_switch_id_rejects_non_integer(self):
        with self.assertRaises(UnsupportedCombat):
            self.switching.switch_atk(11, switch_id='100102')
        self.assertEqual(self.hero.current_atk1, 100101)


class ReachabilityGuard(unittest.TestCase):
    """K1: no loaded spell or buff names 100111/100114 in any buff-id shape."""

    def test_list_valued_buff_ids_are_checked(self):
        refused = {100111, 100114}

        def applied(proto):
            found = set()
            for value in (proto.get('buff_id'), proto.get('buff')):
                if isinstance(value, int):
                    found.add(value)
                elif isinstance(value, (list, tuple)):
                    found.update(entry for entry in value if isinstance(entry, int))
            for row in proto.get('damage') or ():
                value = row.get('buff_id')
                if isinstance(value, int):
                    found.add(value)
                elif isinstance(value, (list, tuple)):
                    found.update(entry for entry in value if isinstance(entry, int))
            return found

        list_rows = [sid for sid, proto in SPELLS.items() if isinstance(proto.get('buff_id'), list)]
        self.assertTrue(list_rows, 'loaded content uses list-valued buff_id rows')
        self.assertEqual([sid for sid, p in SPELLS.items() if applied(p) & refused], [])
        self.assertEqual([bid for bid, p in BUFFS.items() if applied(p) & refused], [])


if __name__ == '__main__':
    unittest.main()
