"""All91 kit-enabled death/reward/scheduled rebirth; explicit numeric damage fixture."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_roster_runtime import combat_for, DATA
from server.combat_gateway.kit_core import Spell
from server.combat_gateway.kit_damage import KitDamage, attribute
from server.combat_gateway.hero_lifecycle import well_position
from server.combat_gateway.match_runtime import MatchRuntime
from server.combat_gateway.building_entities import BuildingEntities
from server.combat_gateway.static_world import DATA as STARTUP
from server.combat_gateway.tests.test_phase7i1_tower import FIXTURE


class RosterDamageLifecycle(unittest.TestCase):
    def test_all91_registered_victims_die_settle_and_reborn_with_kit_cleanup(self):
        for hid in DATA['accepted_heroes']:
            with self.subTest(hero=hid):
                combat = combat_for([1001, hid])
                try:
                    buildings = BuildingEntities(FIXTURE.building_records(), STARTUP['buildings'], guids=combat.guids)
                    runtime = MatchRuntime(combat, 0, lifecycle=buildings)
                    combat.runtime = runtime
                    combat.enable_kits()
                    core = combat.kits
                    attacker, victim = combat.heroes[11], combat.heroes[12]
                    kit = core.heroes[12]
                    combat.economy.add_unit_exp(victim, 10 ** 8)
                    stats = {name: victim.attributes.effective(name) for name in victim.attributes.mods}
                    resource = victim.resource
                    spell = Spell(100121, 'spl2', combat.guids.allocate(), caster_guid=11)
                    buff = core.add_buff(victim, 1007413, None, 0)
                    self.assertGreater(attribute(victim, 'shield'), 0)
                    gold, kills = attacker.gold, attacker.kill_count
                    # Explicit service fixture, not a cast, selection or native trajectory.
                    damage = 2 * (victim.max_health + victim.max_res + attribute(victim, 'shield'))
                    KitDamage(core).deal_damage(dict(type=3, base=damage), attacker, spell, [victim])
                    runtime.advance_to(66)
                    self.assertTrue(victim.is_dead)
                    self.assertTrue(buff.is_released)
                    self.assertFalse(kit.buffs)
                    self.assertFalse(core.timers)
                    self.assertEqual({name: victim.attributes.effective(name) for name in stats}, stats)
                    self.assertGreater(attacker.gold, gold)
                    self.assertEqual(attacker.kill_count, kills + 1)
                    self.assertEqual(combat.deaths[-1]['victim'], 12)
                    self.assertFalse(combat.death_queue)
                    self.assertIsNone(combat.death_drain_blocked)
                    self.assertIn(12, combat.reborn)
                    for now in range(100, 71001, 100):
                        runtime.advance_to(now)
                        if not victim.is_dead:
                            break
                    self.assertFalse(victim.is_dead)
                    self.assertNotIn(12, combat.reborn)
                    self.assertEqual((victim.x, victim.z), well_position(victim.faction))
                    self.assertEqual((victim.health, victim.mana), (victim.max_health, victim.max_mana))
                    # Inherent shield is spent by damage; only ENERGY fills on rebirth.
                    expected = victim.max_res if victim.res_type == 2 else 0 if victim.res_type == 5 else resource
                    self.assertEqual(victim.resource, expected)
                    self.assertTrue(victim.attributes.matches(victim))
                    self.assertIsNone(kit.cur_spell)
                    self.assertEqual(sum(name == 'NotifyUnitReborn' for _, _, name, _ in runtime.journal), 1)
                finally:
                    combat.close()
