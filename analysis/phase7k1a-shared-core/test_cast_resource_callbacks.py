"""Source cost/amount callback order and bounded failed-start cleanup."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway import kit_core


class ResourceCallbacks(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core, self.hero = self.combat.kits, self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.spell = kit_core.Spell(10000, 'common10000', 999)

    def tearDown(self):
        self.combat.close()

    def test_cost_callbacks_use_source_field_specific_names_after_subtraction(self):
        for kind, field, names in ((1, 'mana', ('event_cost_spell', 'event_cost_value')),
                                    (2, 'health', ('cost_spell', 'cost_value')),
                                    (3, 'resource', ('cost_spell', 'cost_value'))):
            with self.subTest(field=field), patch.dict(kit_core.SPELLS[10000], cost_type=kind):
                setattr(self.hero, field, 100)
                calls = []
                self.core.subscribe(self.kit, 'ON_SPELL_COST_RESOURCE', 'test',
                                    lambda **args: calls.append((args, getattr(self.hero, field))))
                self.core.casting.consume_cost(11, self.spell, cost=25)
                self.assertEqual(calls, [({names[0]: self.spell, names[1]: 25}, 75)])

    def test_amount_callback_can_register_cost_callback_before_start_and_recharge(self):
        calls = []
        self.kit.amounts['common10000'] = 1
        self.hero.mana = 100
        def amount(event_spell_slot, event_amount):
            calls.append(('amount', event_spell_slot, event_amount))
            self.core.subscribe(self.kit, 'ON_SPELL_COST_RESOURCE', 'cost',
                                lambda event_cost_spell, event_cost_value:
                                calls.append(('cost', event_cost_spell.spell_id, event_cost_value, self.hero.mana)))
        self.core.subscribe(self.kit, 'ON_SPELL_AMOUNT_CHANGE', 'amount', amount)
        self.core.subscribe(self.kit, 'ON_CAST_SPELL', 'cast',
                            lambda event_spell: calls.append(('cast', event_spell.spell_id)))
        with patch.dict(kit_core.SPELLS[10000], cooldown_amount=2, amount_time=1000, cost_value=25):
            self.assertEqual(self.core.command(11, 'common10000', None), 'started')
            self.assertEqual(calls, [('amount', 'common10000', 0), ('cost', 10000, 25, 75), ('cast', 10000)])
            names = [name for name, _ in events(self.combat)]
            self.assertEqual(names[:3], ['NotifySpellAmount', 'NotifySpellAmount', 'NotifySpellStart'])
            self.combat.tick = 1000
            self.core.advance(1000)
            self.assertEqual(self.kit.amounts['common10000'], 1)
            self.assertEqual(calls[-1], ('amount', 'common10000', 1))

    def test_cooldown_callback_can_register_amount_callback_mid_start(self):
        calls = []
        self.kit.amounts['common10000'] = 1
        def cooldown(**_):
            self.core.subscribe(self.kit, 'ON_SPELL_AMOUNT_CHANGE', 'amount',
                                lambda event_spell_slot, event_amount: calls.append((event_spell_slot, event_amount)))
        self.core.subscribe(self.kit, 'ON_SPELL_ENTER_CD', 'cd', cooldown)
        with patch.dict(kit_core.SPELLS[10000], cooldown_amount=2, amount_time=1000):
            self.assertEqual(self.core.command(11, 'common10000', None), 'started')
            self.assertEqual(calls, [('common10000', 0)])

    def test_cost_exemption_skips_publication(self):
        calls = []
        self.core.subscribe(self.kit, 'ON_SPELL_COST_RESOURCE', 'cost', lambda **args: calls.append(args))
        self.hero.spell_non_cost = True
        before = self.hero.mana
        self.core.casting.consume_cost(11, self.spell, cost=25)
        self.assertEqual((self.hero.mana, calls), (before, []))

    def test_callback_exception_cleans_cast_state_without_rewinding_consumed_mana(self):
        self.hero.mana = 100
        attempted = []
        def broken(**_):
            attempted.append(self.kit.cur_spell)
            raise RuntimeError('cost callback failure')
        self.core.subscribe(self.kit, 'ON_SPELL_COST_RESOURCE', 'cost', broken)
        with patch.dict(kit_core.SPELLS[10000], cost_value=25):
            with self.assertRaisesRegex(RuntimeError, 'cost callback failure'):
                self.core.command(11, 'common10000', None)
        self.assertIsNone(self.kit.cur_spell)
        self.assertEqual(self.hero.status, kit_core.STATUS['NORMAL'])
        self.assertEqual(self.hero.mana, 75)
        self.assertFalse(self.kit.cooldowns)
        self.assertEqual(attempted[0].status, kit_core.E['ESpellCastStatus']['NONE'])
        self.assertNotIn('NotifySpellStart', [name for name, _ in events(self.combat)])

    def test_amount_callback_exception_does_not_leave_a_ghost_cast(self):
        self.kit.amounts['common10000'] = 1
        def broken(**_):
            raise RuntimeError('amount callback failure')
        self.core.subscribe(self.kit, 'ON_SPELL_AMOUNT_CHANGE', 'amount', broken)
        with patch.dict(kit_core.SPELLS[10000], cooldown_amount=2, amount_time=1000):
            with self.assertRaisesRegex(RuntimeError, 'amount callback failure'):
                self.core.command(11, 'common10000', None)
        self.assertIsNone(self.kit.cur_spell)
        self.assertEqual(self.hero.status, kit_core.STATUS['NORMAL'])
        self.assertEqual(self.kit.amounts['common10000'], 0)
        self.assertFalse(self.core.timers)

    def test_failed_start_cancels_already_notified_forbid_icons(self):
        def broken(**_):
            raise RuntimeError('cooldown callback failure')
        self.core.subscribe(self.kit, 'ON_SPELL_ENTER_CD', 'cd', broken)
        with patch.dict(kit_core.SPELLS[10000], forbid_icon=[0]):
            with self.assertRaisesRegex(RuntimeError, 'cooldown callback failure'):
                self.core.command(11, 'common10000', None)
        names = [name for name, _ in events(self.combat)]
        self.assertEqual(names, ['NotifySpellForbid', 'NotifyCancelSpellForbid'])
        self.assertFalse(self.kit.forbids)


if __name__ == '__main__':
    unittest.main()
