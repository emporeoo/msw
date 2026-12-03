"""Source roster learning with shared cooldown, switch and recharge consumers."""
import sys
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_roster_runtime import combat_for, DATA
from test_roster_learning import LEARNING


class RosterLearningServices(unittest.TestCase):
    def test_cooldown_modifier_retimes_every_roster_spell_without_legacy_lookup(self):
        for hid in DATA['accepted_heroes']:
            with self.subTest(hero=hid):
                combat = combat_for([hid])
                self.addCleanup(combat.close)
                combat.enable_kits()
                core, hero = combat.kits, combat.heroes[11]
                combat.economy.add_unit_exp(hero, 10 ** 8)
                kit = core.heroes[11]
                slot = next(slot for slot in kit.slots if slot != 'splp' and slot in hero.spell_up_lv)
                self.assertTrue(core.learn(11, slot))
                sid = kit.slots[slot]
                proto = LEARNING['spells'][str(sid)]
                duration = proto.get('cooldown', 0)
                core.start_cooldown(11, sid, notify=False)
                combat.tick = duration // 4
                remaining = duration - combat.tick
                core.attributes.modify(hero, 'cd_reduce', 'val', .2)
                self.assertAlmostEqual(kit.cooldowns[core.cooldown_key(sid)] - combat.tick,
                                       remaining * .8)
                self.assertIsNone(kit.cur_spell)

    def test_charged_roster_slots_recharge_across_an_upgrade(self):
        for hid, slots in LEARNING['heroes'].items():
            for slot, sid in slots.items():
                proto = LEARNING['spells'][str(sid)]
                if not proto.get('cooldown_amount'):
                    continue
                with self.subTest(hero=hid, slot=slot):
                    combat = combat_for([int(hid)])
                    self.addCleanup(combat.close)
                    combat.enable_kits()
                    core, hero = combat.kits, combat.heroes[11]
                    combat.economy.add_unit_exp(hero, 10 ** 8)
                    self.assertTrue(core.learn(11, slot))
                    kit = core.heroes[11]
                    self.assertEqual(core.spell_amount(11, slot=slot), 1)
                    timer = kit.amount_timer
                    self.assertIsNotNone(timer)
                    combat.tick = proto['amount_time'] // 2
                    self.assertTrue(core.learn(11, slot))
                    self.assertEqual(kit.slots[slot], proto['next_learn_spell'])
                    self.assertEqual(kit.amount_timer, timer)
                    combat.tick = proto['amount_time'] - 1
                    core.advance(combat.tick)
                    self.assertEqual(core.spell_amount(11, slot=slot), 1)
                    combat.tick += 1
                    core.advance(combat.tick)
                    self.assertEqual(core.spell_amount(11, slot=slot), 2)
                    upgraded = LEARNING['spells'][str(kit.slots[slot])]
                    if upgraded['cooldown_amount'] == 3:
                        combat.tick += upgraded['amount_time']
                        core.advance(combat.tick)
                        self.assertEqual(core.spell_amount(11, slot=slot), 3)
                    self.assertIsNone(kit.amount_timer)
                    self.assertFalse(kit.amount_locks)
                    self.assertIsNone(kit.cur_spell)

    def test_switch_chains_follow_current_source_slot_after_upgrades(self):
        for hid in DATA['accepted_heroes']:
            with self.subTest(hero=hid):
                combat = combat_for([hid])
                self.addCleanup(combat.close)
                combat.enable_kits()
                core, hero = combat.kits, combat.heroes[11]
                combat.economy.add_unit_exp(hero, 10 ** 8)
                kit = core.heroes[11]
                for slot in sorted(LEARNING['heroes'][str(hid)]):
                    if slot == 'splp':
                        continue
                    while hero.spell_point and slot in hero.spell_up_lv:
                        self.assertTrue(core.learn(11, slot))
                        current = kit.slots[slot]
                        expected, seen = {}, set(kit.slots.values())
                        sid = LEARNING['spells'][str(current)].get('switch_id')
                        while sid and sid not in seen:
                            seen.add(sid)
                            expected[sid] = slot
                            sid = LEARNING['spells'][str(sid)].get('switch_id')
                        self.assertEqual({sid: owner for sid, owner in kit.switches.items() if owner == slot},
                                         expected)


if __name__ == '__main__':
    unittest.main()
