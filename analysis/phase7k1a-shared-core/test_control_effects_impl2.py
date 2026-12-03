"""Real source silence rows through buff ownership, casting immunity and damage."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase7k2-roster-shell'))
from test_roster_runtime import combat_for
from server.combat_gateway.kit_core import Spell, GOHOME
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.combat_damage import UnsupportedCombat
import extract_effects_impl2 as evidence

SILENCE, RESERVED_SILENCE = 1011064, 905350011


class ControlEffects(unittest.TestCase):
    def setUp(self):
        self.combat = combat_for([1001, 1001])
        self.combat.enable_kits()
        self.core = self.combat.kits
        self.hero, self.caster = self.combat.heroes[11], self.combat.heroes[12]
        self.kit = self.core.heroes[11]
        self.spell = Spell(100121, 'spl2', 999, caster_guid=12)

    def tearDown(self):
        self.combat.close()

    def add(self, buff_id=SILENCE, duration=0):
        return self.core.add_buff(self.hero, buff_id, self.spell, duration)

    def sub(self, event, callback):
        self.core.event_subscribe(11, event, event, 0, callback)

    def names(self):
        return [name for name, _ in self.combat.events]

    def test_source_data_regenerates(self):
        self.assertEqual(json.loads(evidence.TARGET.read_text()), evidence.derive())

    def test_source_silence_has_real_owner_and_blocks_recall_until_expiry(self):
        buff = self.add()
        self.assertEqual(self.hero.active_combat_effects, {'silence'})
        self.assertIs(buff.effects[0].buff, buff)
        self.assertIs(buff.spell, self.spell)
        self.assertEqual(self.core.command(11, 'common10000', None), 'forbidden')
        self.combat.tick = 1000
        self.core.advance(1000)
        self.assertFalse(self.hero.active_combat_effects)
        self.assertFalse(self.kit.effects)
        self.assertEqual(self.core.command(11, 'common10000', None), 'started')

    def test_real_silence_interrupts_actual_recall_and_cleans_its_owned_state(self):
        self.core.command(11, 'common10000', None)
        self.add()
        self.assertIsNone(self.kit.cur_spell)
        self.assertNotIn(GOHOME, self.kit.buffs)
        self.assertIn(SILENCE, self.kit.buffs)
        self.assertFalse(self.kit.hooks.get('ON_TAKE_DAMAGE'))

    def test_level1_prevents_interruption_but_keeps_buff_and_cast_forbid(self):
        self.core.effects.add_immune(self.hero, 700, 1)
        self.core.command(11, 'common10000', None)
        spell = self.kit.cur_spell
        self.add()
        self.assertIs(self.kit.cur_spell, spell)
        self.assertIn(SILENCE, self.kit.buffs)
        self.assertIn('NotifyAddEffectAction', self.names())
        self.core.effects.del_immune(self.hero, 700)
        self.assertIs(self.kit.cur_spell, spell)

    def test_level2_suppresses_action_and_publishes_source_immunity_arguments(self):
        seen = []
        self.sub('ON_IMMUNE_EFFECT', lambda cb, unit, args: seen.append(dict(args)))
        self.core.effects.add_immune(self.hero, 700, 56)
        buff = self.add()
        self.assertIn(SILENCE, self.kit.buffs)
        self.assertNotIn('NotifyAddEffectAction', self.names())
        self.assertIs(seen[0]['event_buff'], buff)
        self.assertIs(seen[0]['event_spell'], self.spell)
        self.assertEqual(seen[0]['event_effect_name'], 'silence')
        self.assertTrue(self.core.effects.visible(self.hero, 'silence'))

    def test_level3_refuses_dispellable_debuff_before_guid_or_buff_mutation(self):
        self.core.effects.add_immune(self.hero, 700, 21)
        seen = []
        self.sub('ON_IMMUNE_EFFECT', lambda cb, unit, args: seen.append(dict(args)))
        before = self.combat.guids.next_guid
        self.assertIsNone(self.add())
        self.assertEqual(self.combat.guids.next_guid, before)
        self.assertFalse(self.kit.buffs)
        self.assertEqual(seen[0]['event_buff_id'], SILENCE)
        self.assertNotIn('event_buff', seen[0])

    def test_level3_transition_dispels_existing_source_debuff(self):
        buff = self.add()
        self.core.effects.add_immune(self.hero, 700, 21)
        self.assertTrue(buff.is_released)
        self.assertFalse(self.kit.effects)
        self.assertFalse(self.hero.active_combat_effects)

    def test_nondebuff_reserved_source_effect_survives_level3_and_death(self):
        self.core.effects.add_immune(self.hero, 700, 21)
        buff = self.add(RESERVED_SILENCE)
        self.assertFalse(buff.effects[0].is_dispel_debuff)
        self.assertTrue(self.core.effects.visible(self.hero, 'silence'))
        self.hero.is_dead = True
        self.core.died(11)
        self.assertIs(self.kit.buffs[RESERVED_SILENCE], buff)

    def test_independent_immunity_owners_merge_levels_and_delete_only_their_key(self):
        self.core.effects.add_immune(self.hero, 700, 1)
        self.core.effects.add_immune(self.hero, 701, 56)
        self.assertTrue(self.core.effects.level(self.hero, 'silence', 2))
        self.core.effects.del_immune(self.hero, 701)
        self.assertTrue(self.core.effects.level(self.hero, 'silence', 1))
        self.assertFalse(self.core.effects.level(self.hero, 'silence', 2))
        self.core.effects.del_immune(self.hero, 700)
        self.assertFalse(self.core.effects.level(self.hero, 'silence'))

    def test_multiple_actual_buff_owners_delete_action_only_after_last_owner(self):
        first = self.add()
        self.add(RESERVED_SILENCE)
        before = self.names().count('NotifyDelEffectAction')
        self.core.del_buff(self.hero, SILENCE, first.guid)
        self.assertTrue(self.core.effects.visible(self.hero, 'silence'))
        self.assertEqual(self.names().count('NotifyDelEffectAction'), before)
        self.core.del_buff(self.hero, RESERVED_SILENCE)
        self.assertFalse(self.hero.active_combat_effects)
        self.assertEqual(self.names().count('NotifyDelEffectAction'), before + 1)

    def test_before_debuff_source_proxy_prevents_addition(self):
        self.sub('ON_BEFORE_DEBUFF', lambda cb, unit, args: args['event_proxy_list'].append(True))
        self.assertIsNone(self.add())
        self.assertFalse(self.kit.buffs)

    def test_effect_callbacks_share_real_effect_and_source_spell(self):
        seen = []
        self.sub('ON_APPLY_EFFECT', lambda cb, unit, args: seen.append(args['event_effect']))
        self.sub('ON_DELETED_EFFECT', lambda cb, unit, args: seen.append(args['event_effect']))
        buff = self.add()
        effect = buff.effects[0]
        self.core.del_buff(self.hero, SILENCE)
        self.assertEqual(seen, [effect, effect])
        self.assertFalse(effect.is_apply)
        self.assertIsNone(effect.buff)

    def test_managed_silence_is_damage_neutral_and_opaque_effects_still_refuse(self):
        self.add()
        before = self.hero.health
        KitDamage(self.core).deal_damage(dict(type=3, base=10), self.caster, self.spell, [self.hero])
        self.assertEqual(self.hero.health, before - 10)
        self.hero.active_combat_effects = {'stun'}
        with self.assertRaises(UnsupportedCombat):
            KitDamage(self.core).deal_damage(dict(type=3, base=10), self.caster, self.spell, [self.hero])

    def test_source_control_counters_and_enter_status_are_recorded_once(self):
        self.combat.tick = 500
        self.add()
        self.assertEqual(self.hero.be_controlled_time_detail, {'silence': 1000})
        self.assertEqual(self.caster.control_time_detail, {'silence': 1000})
        self.assertEqual(self.hero.combat_status_detail, [(True, 500)])
        self.add()
        self.assertEqual(self.hero.be_controlled_time_detail, {'silence': 1000})

    def test_death_and_teardown_release_new_effect_ownership(self):
        buff = self.add()
        effect = buff.effects[0]
        self.hero.is_dead = True
        self.core.died(11)
        self.assertFalse(self.kit.effects)
        self.assertFalse(self.hero.active_combat_effects)
        self.assertFalse(effect.is_apply)
        self.hero.is_dead = False
        other = self.add(RESERVED_SILENCE).effects[0]
        self.core.close()
        self.assertFalse(self.kit.effects)
        self.assertFalse(other.is_apply)
        self.assertIsNone(other.buff)

    def test_native_templates_and_foreign_effect_state_refuse_before_mutation(self):
        before = len(self.combat.events), dict(self.kit.immunes)
        with self.assertRaises(UnsupportedCombat):
            self.core.effects.add_immune(self.hero, 700, 3)
        self.assertEqual((len(self.combat.events), self.kit.immunes), before)
        self.hero.active_combat_effects = True
        with self.assertRaises(UnsupportedCombat):
            self.add()

    def test_source_zero_priority_effect_tracks_active_name_and_immunity_refresh_clears_it(self):
        self.add()
        self.assertEqual(self.hero.active_effect_name, 'silence')
        self.core.effects.add_immune(self.hero, 700, 1)
        self.assertIsNone(self.hero.active_effect_name)
        self.assertTrue(self.core.effects.visible(self.hero, 'silence'))

    def test_explicit_break_spell_branch_overrides_level1(self):
        from server.combat_gateway.kit_effects import DATA
        self.core.effects.add_immune(self.hero, 700, 1)
        self.core.command(11, 'common10000', None)
        with patch.dict(DATA['priority']['silence'], break_spell=True):
            self.add()
        self.assertIsNone(self.kit.cur_spell)


if __name__ == '__main__':
    unittest.main()
