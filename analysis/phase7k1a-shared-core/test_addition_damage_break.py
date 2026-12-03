"""``ON_TAKE_ADDITION_DAMAGE`` also breaks the recall channel (source subscribes both)."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_kit_core_v2 import match, events, hit, load, ROOT
from server.combat_gateway import kit_core

fixture = load('k1a_addition_fixture', ROOT / 'analysis/phase7i1-tower-combat/fixture.py')


class AdditionDamageChannelBreak(unittest.TestCase):
    def setUp(self):
        self.combat, self.runtime = match()
        self.hero = self.combat.heroes[11]
        self.kit = self.combat.kits.heroes[11]

    def tearDown(self):
        self.combat.close()

    def test_recall_subscribes_both_damage_events(self):
        self.hero.x, self.hero.z = -100.0, -100.0
        self.assertEqual(self.combat.kits.command(11, 'common10000', None), 'started')
        spell = self.kit.cur_spell
        self.assertEqual(sorted(self.kit.hooks['ON_TAKE_DAMAGE']), [spell.guid])
        self.assertEqual(sorted(self.kit.hooks['ON_TAKE_ADDITION_DAMAGE']), [spell.guid])

    def test_addition_damage_breaks_the_channel_without_teleport(self):
        self.hero.x, self.hero.z = -100.0, -100.0
        self.assertEqual(self.combat.kits.command(11, 'common10000', None), 'started')
        fixture.advance(self.runtime, 1000)
        mark = len(self.combat.events)
        # ``_apply_health(damage_sub_type=5)`` is the ADDITION row shape.
        attacker = self.combat.heroes[16]
        from server.combat_gateway.combat_damage import ActionContext
        context = ActionContext(attacker, 100101, 1, True, False, 'addition hit', None, 'hit')
        self.combat._apply_health(context, self.hero, 10, 7, False, True, damage_sub_type=5)
        names = [name for name, _ in events(self.combat, mark) if name in kit_core.OP]
        self.assertEqual(names, ['NotifySpellChannel', 'NotifyDestroyFxByGuid', 'NotifyTownPortalStatus',
                                 'NotifySpellEnd', 'NotifyVisualSpellCode', 'NotifyDelEffectAction', 'NotifyDelBuff'])
        end = next(args for name, args in events(self.combat, mark) if name == 'NotifySpellEnd')
        self.assertEqual(end[3], 3)
        fixture.advance(self.runtime, 7000)
        self.assertEqual((self.hero.x, self.hero.z), (-100.0, -100.0))
        self.assertNotIn('NotifyTeleport', [name for name, _ in events(self.combat, mark)])

    def test_ordinary_damage_still_breaks_the_channel(self):
        self.hero.x, self.hero.z = -100.0, -100.0
        self.assertEqual(self.combat.kits.command(11, 'common10000', None), 'started')
        fixture.advance(self.runtime, 1000)
        mark = len(self.combat.events)
        hit(self.combat, 16, 11, 10)
        names = [name for name, _ in events(self.combat, mark) if name in kit_core.OP]
        self.assertEqual(names[0], 'NotifySpellChannel')
        self.assertIn('NotifySpellEnd', names)

    def test_end_unsubscribes_both_events(self):
        self.hero.x, self.hero.z = -100.0, -100.0
        self.assertEqual(self.combat.kits.command(11, 'common10000', None), 'started')
        self.combat.kits.end(11)
        self.assertEqual(self.kit.hooks.get('ON_TAKE_DAMAGE'), {})
        self.assertEqual(self.kit.hooks.get('ON_TAKE_ADDITION_DAMAGE'), {})


if __name__ == '__main__':
    unittest.main()
