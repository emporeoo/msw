"""Resource modifier callbacks, captured return values and reentrant notifications."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_kit_core_v2 import match, events
from server.combat_gateway.kit_damage import KitDamage
from server.combat_gateway.kit_core import Spell


class ModifierCallbacks(unittest.TestCase):
    def setUp(self):
        self.combat, _ = match()
        self.core = self.combat.kits
        self.hero = self.combat.heroes[11]
        self.kit = self.core.heroes[11]
        self.economy = self.combat.economy
        self.core.attributes.modify(self.hero, 'max_res', 'val', 100)
        self.hero.resource = 50
        self.calls = []

    def tearDown(self):
        self.combat.close()

    def hook(self, event, callback):
        self.core.subscribe(self.kit, event, event, callback)

    def test_mana_zero_repeats_at_zero_and_precedes_notification(self):
        self.hero.mana = 5
        start = len(self.combat.events)
        self.hook('ON_MANA_ZERO', lambda: self.calls.append((self.hero.mana, len(self.combat.events))))
        self.economy.modify_mana(self.hero, -10)
        self.economy.modify_mana(self.hero, 0, notify=False)
        self.assertEqual(self.calls, [(0, start), (0, start + 1)])
        self.assertEqual([name for name, _ in events(self.combat, start)], ['NotifyUnitMana'])

    def test_mana_zero_callback_refill_is_used_by_notification(self):
        self.hero.mana = 1
        self.hook('ON_MANA_ZERO', lambda: self.economy.modify_mana(self.hero, 20, notify=False))
        start = len(self.combat.events)
        self.economy.modify_mana(self.hero, -10)
        self.assertEqual(self.hero.mana, 20)
        self.assertEqual(events(self.combat, start)[0][1][1], 20)

    def test_resource_change_then_max_then_notification_and_captured_delta(self):
        start = len(self.combat.events)
        self.hook('ON_RESOURCE_CHANGE', lambda **args: self.calls.append(('change', args, len(self.combat.events))))
        self.hook('ON_MAX_RESOURCE', lambda: self.calls.append(('max', self.hero.resource, len(self.combat.events))))
        self.assertEqual(self.economy.modify_resource(self.hero, 200), 50)
        self.assertEqual(self.calls, [('change', dict(old_value=50, new_value=100), start), ('max', 100, start)])
        self.assertEqual([name for name, _ in events(self.combat, start)], ['NotifyUnitResource'])

    def test_unchanged_max_still_publishes_max_without_change(self):
        self.hero.resource = 100
        self.hook('ON_RESOURCE_CHANGE', lambda **args: self.fail('unchanged value'))
        self.hook('ON_MAX_RESOURCE', lambda: self.calls.append('max'))
        self.assertEqual(self.economy.modify_resource(self.hero, 10, notify=False), 0)
        self.assertEqual(self.calls, ['max'])

    def test_change_callback_spends_resource_but_outer_max_uses_snapshot(self):
        def change(old_value, new_value):
            self.calls.append(('change', old_value, new_value))
            if new_value == 100:
                self.economy.modify_resource(self.hero, -30, notify=False)
        self.hook('ON_RESOURCE_CHANGE', change)
        self.hook('ON_MAX_RESOURCE', lambda: self.calls.append(('max', self.hero.resource)))
        start = len(self.combat.events)
        self.assertEqual(self.economy.modify_resource(self.hero, 50), 50)
        self.assertEqual(self.calls, [('change', 50, 100), ('change', 100, 70), ('max', 70)])
        self.assertEqual(events(self.combat, start)[0][1][1], 70)

    def test_dead_gate_and_ignore_die_resource_cure_deliver_only_supported_events(self):
        self.hero.is_dead = True
        self.hook('ON_MANA_ZERO', lambda: self.fail('dead mana'))
        self.hook('ON_RESOURCE_CHANGE', lambda **args: self.calls.append(args))
        self.economy.modify_mana(self.hero, -9999)
        self.assertEqual(self.economy.modify_resource(self.hero, 10), 0)
        damage = KitDamage(self.core)
        spell = Spell(100121, 'spl2', 999)
        self.assertEqual(damage.deal_cure(dict(type=8, base=20), self.hero, spell, [self.hero]), (20, 20))
        self.assertEqual(self.calls, [dict(old_value=50, new_value=70)])

    def test_regeneration_publishes_callbacks_without_per_unit_notifications(self):
        self.hero.mana = self.hero.max_mana
        self.hero.res_type = 3
        self.core.attributes.modify(self.hero, 'res_regen', 'val', 20)
        self.hook('ON_RESOURCE_CHANGE', lambda **args: self.calls.append(args))
        start = len(self.combat.events)
        self.economy.regen(5000)
        self.assertEqual(self.calls, [dict(old_value=50, new_value=70)])
        self.assertNotIn('NotifyUnitResource', [name for name, _ in events(self.combat, start)])

    def test_callback_exception_retains_mutation_and_prevents_notification(self):
        def broken(**args):
            raise RuntimeError('resource callback failure')
        self.hook('ON_RESOURCE_CHANGE', broken)
        start = len(self.combat.events)
        with self.assertRaisesRegex(RuntimeError, 'resource callback failure'):
            self.economy.modify_resource(self.hero, 10)
        self.assertEqual((self.hero.resource, len(self.combat.events)), (60, start))


if __name__ == '__main__':
    unittest.main()
