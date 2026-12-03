"""Source timer/batch boundaries and real runtime replication for tower levels."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from server.combat_gateway.tests.test_selection_accept import unpack


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fixture=load('tower_levels_source_fixture',ROOT/'analysis/phase7i1-tower-combat/fixture.py')
ORACLE=json.loads((HERE/'source_preflight.json').read_text())


def match(enabled=True):
    combat,runtime=fixture.full_match()
    combat.tower_levels_enabled=enabled
    combat.towers.start_objectives()
    return combat,runtime


def finish(levels,now):
    while levels.pending:
        now+=67
        levels.resume(now)


class TowerLevelTests(unittest.TestCase):
    def test_source_and_inert_timing_preflights_reproduce(self):
        for stem in ['source_preflight','timing_preflight']:
            module=load('tower_'+stem,HERE/(stem+'.py'))
            expected=json.loads((HERE/(stem+'.json')).read_text())
            self.assertEqual(module.derive(),expected)

    def test_flag_off_preserves_level_zero(self):
        combat,runtime=match(False)
        try:
            fixture.advance(runtime,49000)
            self.assertIsNone(combat.towers.levels)
            self.assertTrue(all(combat.towers.row(guid).level==0 for guid in combat.towers.spells))
            self.assertNotIn('NotifyMonsterLevelUp',[name for _,_,name,_ in runtime.journal])
        finally:
            combat.close()

    def test_threshold_and_yield_before_fifth_reinitialization(self):
        combat,_=match()
        try:
            levels=combat.towers.levels
            guids=sorted(combat.towers.spells)
            levels.update(47998)
            self.assertEqual(levels.current_map_level,0)
            levels.update(47999)
            self.assertEqual(levels.current_map_level,1)
            self.assertEqual(list(combat.economy.mod_queue),guids[:4])
            self.assertEqual(levels.levels[guids[4]],1)
            self.assertEqual(levels.levels[guids[5]],0)
            self.assertEqual(unpack(combat.events[-1][1]),[1,267])
            sizes=[len(combat.economy.mod_queue)]
            combat.economy.mod_queue.clear()
            now=47999
            while levels.pending:
                now+=67
                levels.resume(now)
                sizes.append(len(combat.economy.mod_queue))
                combat.economy.mod_queue.clear()
            self.assertEqual(sizes,[4,5,5,5,3])
        finally:
            combat.close()

    def test_all_templates_all51levels_and_no_health_refill(self):
        combat,_=match()
        try:
            levels=combat.towers.levels
            hp=deepcopy(combat.towers.buildings.hp)
            combat.towers.buildings.hp[21]=100
            hp[21]=100
            for level in range(51):
                now=17999+level*30000
                if level:
                    levels.update(now)
                    finish(levels,now)
                for guid in combat.towers.spells:
                    row=combat.towers.row(guid)
                    expected=ORACLE['levels'][str(row.unit_id)][level]
                    self.assertEqual(row.level,level)
                    self.assertEqual({key:mod.result for key,mod in levels.mods[guid].items()},expected)
                self.assertEqual(combat.towers.buildings.hp,hp)
                combat.economy.mod_queue.clear()
            before=len(combat.events)
            levels.update(17999+51*30000)
            self.assertEqual(levels.current_map_level,50)
            self.assertEqual(len(combat.events),before)
        finally:
            combat.close()

    def test_dead_at_iteration_is_skipped_and_dead_pending_mod_is_not_sent(self):
        combat,_=match()
        try:
            levels=combat.towers.levels
            guids=sorted(combat.towers.spells)
            combat.towers.buildings.units[guids[0]]['is_dead']=True
            levels.update(78000)
            self.assertNotIn(guids[0],combat.economy.mod_queue)
            paused=guids[5]
            combat.towers.buildings.units[paused]['is_dead']=True
            levels.resume(78067)
            self.assertIn(paused,combat.economy.mod_queue)
            combat.economy.flush_mods()
            rows=unpack(combat.events[-1][1])[0]
            self.assertNotIn(paused,[guid for guid,_ in rows])
        finally:
            combat.close()

    def test_overflow_sets_level_cap_without_attribute_reinitialization(self):
        combat,_=match()
        try:
            levels=combat.towers.levels
            guid=min(combat.towers.spells)
            pinned=combat.towers.pinned
            before=deepcopy(levels.mods[guid])
            def proto(value):
                row=pinned(value)
                return {**row,'base_level':1} if value==guid else row
            with patch.object(combat.towers,'pinned',side_effect=proto):
                levels.update(1517999)
                finish(levels,1517999)
            self.assertEqual(levels.levels[guid],50)
            self.assertEqual(levels.mods[guid],before)
            self.assertNotIn(guid,combat.economy.mod_queue)
        finally:
            combat.close()

    def test_runtime267_before235_before261_and_timer_resume_before_buildings(self):
        combat,runtime=match()
        try:
            fixture.advance(runtime,48000)
            rows=[(frame,name,unpack(packet)) for frame,_,name,packet in runtime.journal
                  if name in ['NotifyMonsterLevelUp','NotifyTickTimeSync','NotifyCombineUnitMod']]
            first=next(i for i,row in enumerate(rows) if row[1]=='NotifyMonsterLevelUp')
            self.assertEqual([row[1] for row in rows[first:first+3]],
                             ['NotifyMonsterLevelUp','NotifyTickTimeSync','NotifyCombineUnitMod'])
            self.assertEqual(len(rows[first+2][2][0]),4)
            seen=[]
            original=combat.towers._update_buildings
            def observe(now):
                seen.append((now,len(combat.economy.mod_queue)))
                return original(now)
            with patch.object(combat.towers,'_update_buildings',side_effect=observe):
                runtime.advance_to(48066)
            self.assertEqual(seen,[(48066,5)])
        finally:
            combat.close()

    def test_close_discards_pending_coroutines(self):
        combat,_=match()
        levels=combat.towers.levels
        levels.update(48000)
        self.assertTrue(levels.pending)
        combat.close()
        self.assertFalse(levels.pending)
        self.assertIsNone(levels.towers)

    def test_paired_configuration_propagates_and_mismatch_is_refused(self):
        from server.combat_gateway.building_entities import BuildingEntities
        from server.combat_gateway.paired_match import PairedMatch
        from server.combat_gateway.static_world import DATA
        shared=PairedMatch()
        shared.building_entities=BuildingEntities(fixture.building_records(),DATA['buildings'])
        combat=shared.bind_combat(fixture.hero_records(),{11},origin_ms=0,tower_levels_enabled=True)
        try:
            self.assertIsNotNone(combat.towers.levels)
            self.assertIs(shared.bind_combat(fixture.hero_records(),{11},origin_ms=0,tower_levels_enabled=True),combat)
            with self.assertRaisesRegex(ValueError,'configuration differs'):
                shared.bind_combat(fixture.hero_records(),{11},origin_ms=0,tower_levels_enabled=False)
        finally:
            combat.close()

    def test_j2_soldier_enhance_scenarios_with_level10_towers(self):
        from server.combat_gateway.tower_levels import TowerLevels
        legacy=load('levelled_j2_enhance',ROOT/'analysis/phase7j2-continuous-waves/tests/test_continuous_gameplay.py')
        original=legacy.match
        def levelled():
            combat,runtime=original()
            combat.tower_levels_enabled=True
            levels=combat.towers.levels=TowerLevels(combat.towers)
            levels.update(317999)
            finish(levels,317999)
            self.assertTrue(all(combat.towers.row(guid).level==10 for guid in combat.towers.spells))
            return combat,runtime
        with patch.object(legacy,'match',side_effect=levelled):
            result=unittest.TestResult()
            legacy.EnhanceAcceptance('test_all_ratio_branches_are_once_and_one_frame_delayed').run(result)
        self.assertTrue(result.wasSuccessful(),result.errors+result.failures)

    def test_continuous_tower_golden_reproduces(self):
        golden=load('tower_levels_golden_test',HERE/'golden_tower_levels.py')
        self.assertEqual(golden.encoded(),(HERE/'golden_tower_levels_v1.json').read_bytes())

    def test_tower_reward_pools_remain_source_constant_at_each_level(self):
        rewards=json.loads((ROOT/'server/combat_gateway/tower_reward_data.json').read_text())['towers']
        for level in range(51):
            with self.subTest(level=level):
                combat,_=match()
                try:
                    levels=combat.towers.levels
                    if level:
                        levels.update(17999+level*30000)
                        finish(levels,17999+level*30000)
                    target=combat.towers.target(24)
                    hero=combat.heroes[11]
                    hero.x,hero.z=target.x,target.z
                    before={h.guid:h.gold for h in combat.heroes.values()}
                    combat.towers._settle_destruction(target,hero)
                    row=rewards[str(target.unit_id)]
                    for h in combat.heroes.values():
                        expected=int(row['share_gold']/5)+(row['assist_gold'] if h is hero else 0) if h.faction==1 else 0
                        self.assertEqual(h.gold-before[h.guid],expected)
                finally:
                    combat.close()


if __name__=='__main__':
    unittest.main()
