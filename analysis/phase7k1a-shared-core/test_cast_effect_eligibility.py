"""Source buff eligibility and actual recall command refusal, without control-buff exposure."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match
from server.combat_gateway import kit_core
from server.combat_gateway.combat_damage import UnsupportedCombat


class CastEffects(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.casting = self.core.casting
        self.spell = kit_core.Spell(10000, 'common10000', 999)

    def tearDown(self):
        self.combat.close()

    def test_inherited_control_flags_reject_cast_before_guid_cost_or_events(self):
        for name in ('silence', 'stun', 'frozen', 'charm'):
            self.hero.active_combat_effects = {name}
            before = self.combat.guids.next_guid, self.hero.mana, len(self.combat.events)
            self.assertEqual(self.core.command(11, 'common10000', None), 'forbidden')
            self.assertEqual((self.combat.guids.next_guid, self.hero.mana, len(self.combat.events)), before)
            self.assertIsNone(self.core.heroes[11].cur_spell)
        self.hero.active_combat_effects = ()
        self.assertEqual(self.core.command(11, 'common10000', None), 'started')

    def test_no_attack_precedes_active_taunt_exemption(self):
        attack = kit_core.Spell(100101, 'atk1', 998)
        self.hero.active_effect_name = 'taunt'
        self.hero.active_combat_effects = {'no_attack', 'taunt'}
        self.assertFalse(self.casting.check_buff(11, attack))
        self.hero.active_combat_effects = {'stun', 'taunt'}
        self.assertTrue(self.casting.check_buff(11, attack))
        self.hero.active_effect_name = None
        self.assertFalse(self.casting.check_buff(11, attack))

    def test_explicit_immunity_branch_checks_source_list_and_template_membership(self):
        with patch.dict(kit_core.SPELLS[10000], is_spell_check_immune=True, casting_immune_effect=1):
            self.hero.active_combat_effects = {'stun'}
            self.assertTrue(self.casting.check_buff(11, self.spell))
            self.hero.active_combat_effects = {'hithulk'}
            self.assertFalse(self.casting.check_buff(11, self.spell))
            self.hero.active_combat_effects = {'out_of_control'}
            self.assertTrue(self.casting.check_buff(11, self.spell))
        self.assertFalse(self.casting.check_buff(11, self.spell))

    def test_explicit_immunity_without_template_preserves_source_bypass(self):
        self.hero.active_combat_effects = {'stun'}
        with patch.dict(kit_core.SPELLS[10000], is_spell_check_immune=True, casting_immune_effect=None):
            self.assertTrue(self.casting.check_buff(11, self.spell))

    def test_same_current_spell_charge_key_presence_bypasses_effect_check(self):
        self.hero.active_combat_effects = {'stun'}
        self.core.heroes[11].cur_spell = self.spell
        with patch.dict(kit_core.SPELLS[10000], charge_immune_effect=False):
            self.assertTrue(self.casting.check_buff(11, self.spell))
            self.core.heroes[11].cur_spell = None
            self.assertFalse(self.casting.check_buff(11, self.spell))

    def test_global_and_cannot_forbid2_precedence_with_control_effects(self):
        self.hero.active_combat_effects = {'silence'}
        self.casting.set_forbid(11, 'common10000')
        with patch.dict(kit_core.SPELLS[10000], cannot_forbid2=False):
            self.assertFalse(self.casting.is_forbidden(11, self.spell))
            self.casting.set_forbid(11, None)
            self.assertTrue(self.casting.is_forbidden(11, self.spell))

    def test_opaque_unknown_effects_and_unknown_templates_refuse(self):
        for effects in (True, {'not_a_source_effect'}, [42]):
            self.hero.active_combat_effects = effects
            with self.assertRaises(UnsupportedCombat):
                self.casting.is_forbidden(11, self.spell)
        self.hero.active_combat_effects = {'stun'}
        with patch.dict(kit_core.SPELLS[10000], is_spell_check_immune=True, casting_immune_effect=999999):
            with self.assertRaises(UnsupportedCombat):
                self.casting.check_buff(11, self.spell)


if __name__ == '__main__':
    unittest.main()
