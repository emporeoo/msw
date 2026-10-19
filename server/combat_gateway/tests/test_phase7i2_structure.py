"""Source-oracle, production-input and receiver contracts for structure victory."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import msgpack

from server.combat_gateway.building_entities import unit_ref
from server.combat_gateway.combat_damage import UnsupportedCombat
from server.combat_gateway.match_end import MatchEnd
from server.combat_gateway.movement import Movement
from server.combat_gateway.tests.test_movement import moving_session, intent
from server.combat_gateway.tests.test_phase7f2_attack import attack
from server.combat_gateway.tests.test_phase7i1_tower import FIXTURE, drive, frame, send_attack, opening_protections, ORACLE
from server.combat_gateway.tests.test_selection_accept import unpack
from server.combat_gateway.tower_combat import STRUCTURES

ROOT = Path(__file__).resolve().parents[3]
PHASE = ROOT / 'analysis/phase7i2-structure-victory'
GRAPH = {21: [22], 22: [23], 25: [24], 26: [25], 27: [21,35,28],
         28: [29], 29: [30], 32: [31], 33: [32], 34: [26,40,33],
         35: [36], 36: [37], 39: [38], 40: [39]}
# BUILDING_FLAG (66) pedestals with a pre_die_list: protected too (correction F1).
PEDESTALS = {45: [22], 46: [23], 49: [24], 50: [25], 51: [29], 52: [30],
             55: [31], 56: [32], 57: [36], 58: [37], 61: [38], 62: [39]}


def full_match():
    engine, runtime = FIXTURE.full_match()
    engine.towers.start_objectives()
    engine.match_end = MatchEnd('map', {11: 1},
        lambda t,f: dict(map_guid='map', match_id=6, reason=5,
                         failed_faction=[f], game_time=t//1000), {1:27,2:34}, lock=engine.lock)
    return engine, runtime


def owner(engine, runtime, target_guid, gap=20):
    target = engine.tower_target(target_guid)
    hero = engine.heroes[11]
    hero.x, hero.z = target.x + target.model_radius + gap, target.z
    movement = Movement(11, hero.actor_guid, hero.x, hero.z, 36)
    engine.attacks.bind_owner(movement)
    runtime.register_lane(movement, hero.faction)
    return hero, movement


def stage_lane(engine, lane=(24,25,26)):
    """Disclosed prerequisite fixture; lethal-path tests use real input afterwards."""
    for guid in lane:
        target = engine.tower_target(guid)
        target.health = 0
        engine.towers.after_tower_hit(target, 11)


class SourceTests(unittest.TestCase):
    def test_hash_gated_data_reproduces(self):
        spec = importlib.util.spec_from_file_location('i2_extract', PHASE / 'extract_structure_data.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(json.loads(json.dumps(module.extract())), STRUCTURES)

    def test_map_spell_defence_v1(self):
        engine, _ = FIXTURE.full_match()
        for guid in engine.towers.spells:
            bd, protections = opening_protections(engine, guid)
            faction = engine.towers._record(guid)['faction']
            for now in (0, 179999, 180000):
                expected = ORACLE.tower_damage_reduce(bd, protections, now)
                if faction == 1:
                    expected *= Fraction(4, 5)
                self.assertAlmostEqual(engine.towers.damage_reduce(guid, now), float(expected))
        self.assertAlmostEqual(engine.towers.damage_reduce(23, 0), .096)
        self.assertAlmostEqual(engine.towers.damage_reduce(24, 0), .12)

    def test_well_and_base_numbers_are_source_rows(self):
        self.assertEqual(STRUCTURES['buffs']['100161']['attr'], [{'id':1056, 'value':.2}])
        self.assertEqual(STRUCTURES['map_spell_attr']['attr_name'], 'damage_reduce')
        for uid in ('4075','4076'):
            row = STRUCTURES['buildings'][uid]
            spell = STRUCTURES['spells'][str(row['atk1'])]
            self.assertEqual(row['attr_lambda']['atk_damage']['lambda'], 'lambda level: 9999')
            self.assertEqual(spell['shape'][1]['data1']['lambda'], 'lambda distance: 55.0')
            self.assertEqual(spell['code'], 'well_atk')
        self.assertEqual(STRUCTURES['buffs']['2051101'], {'max_amount':3,'max_duration':3000})


class ProtectionTests(unittest.TestCase):
    def test_exact_initial_graph_and_immunity_wire(self):
        engine, _ = full_match()
        structures = engine.towers.structures
        self.assertEqual({g:p for g,p in structures.remaining.items() if p}, GRAPH | PEDESTALS)
        self.assertEqual(set(structures.protected), set(GRAPH) | set(PEDESTALS))
        self.assertTrue(all(not value for value in structures.all_pre_die.values()))
        frames = [unpack(f) for _, n,f in engine.towers.buildings.events if n=='NotifyAddImmune']
        self.assertEqual(len(frames), 28)
        for guid, key in structures.protected.items():
            self.assertIn([unit_ref(guid), key,104,669], frames)
        self.assertEqual(len({v[1] for v in frames}), 28)

    def test_protected_target_input_never_damages_or_pays(self):
        for guid in (25,26,34):
            engine, runtime = full_match()
            hero, movement = owner(engine, runtime, guid)
            hp, gold = engine.towers.buildings.hp[guid], hero.gold
            send_attack(engine, movement, guid)
            drive(runtime, 2000)
            self.assertEqual(engine.towers.buildings.hp[guid], hp)
            self.assertEqual(hero.gold, gold)
            self.assertFalse(any(n=='NotifyUIKillTowerEvent' for _,n,_ in engine.towers.buildings.events))
            self.assertFalse(engine.match_end.is_gameover)

    def test_same_lane_unlock_and_any_tier_three_unlocks_base(self):
        for lane in ((24,25,26),(31,32,33),(38,39,40)):
            engine, _ = full_match()
            s = engine.towers.structures
            stage_lane(engine, lane)
            self.assertNotIn(34, s.protected)
            self.assertEqual(s.remaining[34], [g for g in (26,40,33) if g != lane[-1]])
            self.assertIn(27, s.protected)
            for other in ({25,26,32,33,39,40} - set(lane)):
                self.assertIn(other, s.protected)

    def test_both_factions_are_symmetric(self):
        engine, _ = full_match()
        for guid in (23,22,21):
            target=engine.tower_target(guid)
            target.health=0
            engine.towers.after_tower_hit(target,16)
        self.assertNotIn(27, engine.towers.structures.protected)
        self.assertIn(34, engine.towers.structures.protected)

    def test_repeated_unlock_is_once_and_removes_remaining_after_any_unlock(self):
        engine, _ = full_match()
        stage_lane(engine)
        s=engine.towers.structures
        before=len(engine.towers.buildings.events)
        for _ in range(3):
            s.on_death(26)
        self.assertEqual(len(engine.towers.buildings.events),before)
        stage_lane(engine,(31,32,33))
        self.assertEqual(s.remaining[34],[40])
        removes=[unpack(f)[0] for _,n,f in engine.towers.buildings.events if n=='NotifyDelImmune']
        self.assertEqual(removes.count(unit_ref(34)),1)

    def test_out_of_order_lethal_is_rejected_before_rewards(self):
        engine,_=full_match()
        target=engine.tower_target(26)
        target.health=0
        before=deepcopy(engine.gold_rows())
        with self.assertRaises(UnsupportedCombat):
            engine.towers.after_tower_hit(target,11)
        self.assertEqual(engine.gold_rows(),before)
        self.assertFalse(target.is_dead)

    def test_unlock_receiver_gets_ref_and_matching_integer_key_before_death(self):
        engine,_=full_match()
        key=engine.towers.structures.protected[25]
        stage_lane(engine,(24,))
        rows=[(n,unpack(f)) for _,n,f in engine.towers.buildings.events]
        unlock=next(i for i,(n,v) in enumerate(rows) if n=='NotifyDelImmune' and v[0]==unit_ref(25))
        death=next(i for i,(n,v) in enumerate(rows) if n=='NotifyUnitDie' and v[1]==unit_ref(24))
        self.assertLess(unlock,death)
        self.assertEqual(rows[unlock][1],[unit_ref(25),key,670])
        unit=SimpleNamespace(immune={key:104})
        ref,received_key,_=rows[unlock][1]
        resolved={25:unit}[int(ref.data)]
        del resolved.immune[received_key]
        self.assertEqual(unit.immune,{})


def source_run_notify(class_name):
    """RunNotify parameter names of an original receiver, read from hash-gated source text."""
    import ast, hashlib
    name = 'recovered-client/original/py/a5449be1.py'
    pins = json.loads((PHASE / 'source_hashes.json').read_text())
    data = (ROOT / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != pins[name]:
        raise ValueError('receiver source pin changed')
    tree = ast.parse(data.decode('utf-8'))
    node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == class_name)
    run = next(n for n in node.body if isinstance(n, ast.FunctionDef) and n.name == 'RunNotify')
    return [a.arg for a in run.args.args], len(run.args.defaults)


class CorrectionTests(unittest.TestCase):
    """Owner-authorized 7I-2 correction: BUILDING_FLAG protection (F1) and 661/662 (F2)."""

    def test_source_skip_rule_protects_pedestals_not_doors_wells_or_gods(self):
        engine, _ = full_match()
        catalog = engine.towers.buildings.catalog
        protected = engine.towers.structures.protected
        self.assertEqual({catalog[g]['sub_type'] for g in PEDESTALS}, {66})
        self.assertTrue(all(catalog[g]['sub_type'] not in (64, 65, 67) for g in protected))
        self.assertFalse({41, 42, 43, 44} & set(protected))
        self.assertEqual(sorted(g for g in catalog if catalog[g]['sub_type'] == 66
                                and engine.towers.structures.remaining.get(g)), sorted(PEDESTALS))

    def test_each_immunity_is_followed_by_its_protection_buff_in_source_order(self):
        engine, _ = full_match()
        protected = engine.towers.structures.protected
        rows = [(n, unpack(f)) for _, n, f in engine.towers.buildings.events
                if n in ('NotifyAddImmune', 'NotifyAddBuff')]
        chain = rows[:2 * len(protected)]
        self.assertEqual([n for n, _ in chain], ['NotifyAddImmune', 'NotifyAddBuff'] * len(protected))
        order = [int(v[0].data) for n, v in chain if n == 'NotifyAddBuff']
        self.assertEqual(order, sorted(protected))  # ascending building_dict iteration
        keys = [protected[g] for g in order]
        self.assertEqual(keys, list(range(keys[0], keys[0] + len(keys))))
        for (_, immune), (_, buff) in zip(chain[::2], chain[1::2]):
            self.assertEqual(immune[1:], [immune[1], 104, 669])
            self.assertEqual(buff, [immune[0], immune[0], 100036, immune[1], 0, 0, 1,
                                    None, False, None, 661])
        self.assertFalse(any(n == 'NotifyAddBuff' for n, _ in rows[2 * len(protected):]))

    def test_unlock_sends_670_then_662_per_post_tower_before_the_death(self):
        engine, _ = full_match()
        structures = engine.towers.structures
        keys = {g: structures.protected[g] for g in (22, 46)}
        cursor = len(engine.towers.buildings.events)
        target = engine.tower_target(23)
        target.health = 0
        engine.towers.after_tower_hit(target, 16)
        rows = [(n, unpack(f)) for _, n, f in engine.towers.buildings.events[cursor:]]
        names = [n for n, _ in rows]
        start = names.index('NotifyDelImmune')
        self.assertEqual(rows[start:start + 4], [
            ('NotifyDelImmune', [unit_ref(22), keys[22], 670]),
            ('NotifyDelBuff', [unit_ref(22), 100036, keys[22], unit_ref(22), 662]),
            ('NotifyDelImmune', [unit_ref(46), keys[46], 670]),
            ('NotifyDelBuff', [unit_ref(46), 100036, keys[46], unit_ref(46), 662])])
        self.assertLess(names.index('NotifyUIKillTowerEvent'), start)
        death = next(i for i, (n, v) in enumerate(rows) if n == 'NotifyUnitDie' and v[1] == unit_ref(23))
        self.assertGreater(death, start + 3)
        self.assertNotIn(22, structures.protected)
        self.assertNotIn(46, structures.protected)
        for _ in range(2):
            structures.on_death(23)
        self.assertEqual(sum(n == 'NotifyDelBuff' for _, n, _ in engine.towers.buildings.events), 2)

    def test_buff_wire_matches_original_receiver_arity_types_and_state(self):
        engine, _ = full_match()
        add_params, add_defaults = source_run_notify('NotifyAddBuff')
        del_params, del_defaults = source_run_notify('NotifyDelBuff')
        self.assertEqual(add_params, ['unit', 'caster', 'buff_id', 'buff_guid', 'left_duration',
            'max_duration', 'amount', 'spell_id', 'is_dispel_debuff', 'extra_proto'])
        self.assertEqual((del_params, add_defaults, del_defaults),
                         (['unit', 'buff_id', 'buff_guid', 'caster'], 2, 1))
        stage_lane(engine, (24,))
        raw = {n: [unpack(f) for _, m, f in engine.towers.buildings.events if m == n]
               for n in ('NotifyAddBuff', 'NotifyDelBuff')}
        units = {}
        for args in raw['NotifyAddBuff']:
            # Base PackParms is a pass-through and NewPackParams never trims (its callable()
            # check receives an ArgSpec), so every RunNotify argument travels explicitly.
            self.assertEqual(len(args) - 1, len(add_params))
            unit, caster = args[0], args[1]
            self.assertEqual((unit.code, caster.code, caster), (43, 43, unit))
            self.assertEqual([type(v) for v in args[2:]], [int, int, int, int, int, type(None),
                                                           bool, type(None), int])
            units.setdefault(int(unit.data), {})[args[3]] = args[2]  # buff_info_dict[guid]
        for args in raw['NotifyDelBuff']:
            self.assertEqual(len(args) - 1, len(del_params))
            self.assertEqual([type(v) for v in args[1:]], [int, int, type(args[0]), int])
            units[int(args[0].data)].pop(args[2])  # DelBuffFromProto: guid must be present
        self.assertEqual({g for g, buffs in units.items() if not buffs}, {25, 49})
        self.assertEqual(len([g for g, buffs in units.items() if buffs]), 24)


class WellTests(unittest.TestCase):
    def test_attack_uses_shared_bullet_damage_and_hero_death(self):
        engine,runtime=full_match()
        for hero in engine.heroes.values():
            hero.x,hero.z=0,0
        hero=engine.heroes[11]
        hero.x,hero.z=520,500
        drive(runtime,2000)
        spell=engine.towers.spells[42]
        self.assertGreater(spell.hits,0)
        self.assertTrue(hero.is_dead)
        self.assertIn(11,engine.reborn)
        self.assertTrue(any(n=='NotifyUIKillHeroEvent' for n,_ in engine.events))
        create=next(unpack(f) for n,f in engine.events if n=='NotifyCreateBullet')
        self.assertEqual(create[0][21],3)

    def test_no_ally_or_outside_attack(self):
        engine,runtime=full_match()
        for hero in engine.heroes.values():
            hero.x,hero.z=0,0
        engine.heroes[16].x,engine.heroes[16].z=500,500
        engine.heroes[11].x,engine.heroes[11].z=570,500
        drive(runtime,2000)
        self.assertEqual(engine.towers.spells[42].attacks,0)

    def test_first_iteration_no_heal_then_ten_percent_with_cap_and_refs(self):
        engine,runtime=full_match()
        hero=engine.heroes[11]
        hero.x,hero.z=-500,-500
        hero.health=hero.max_health/2
        hero.no_regen=True
        drive(runtime,264)
        status=[unpack(f) for n,f in engine.events if n=='NotifyQuanshuiStatus']
        self.assertIn([unit_ref(11),True,408],status)
        self.assertFalse(any(n=='NotifyUnitCure' for n,_ in engine.events))
        hero.no_regen=False
        drive(runtime,900)
        cures=[unpack(f) for n,f in engine.events if n=='NotifyUnitCure' and unpack(f)[0]==unit_ref(11)]
        self.assertEqual(len(cures),1)
        self.assertEqual(cures[0][2],int(hero.max_health*.1))
        hero.health=hero.max_health-1
        drive(runtime,1452)
        self.assertEqual(hero.health,hero.max_health)

    def test_leave_enemy_boundary_no_regen_fake_dead_and_death(self):
        engine,runtime=full_match()
        hero=engine.heroes[11]
        hero.x,hero.z=-430,-500
        drive(runtime,264)
        self.assertNotIn(11,engine.towers.structures.inside)
        hero.x=-500
        hero.health=hero.max_health/2
        hero.no_regen=True
        drive(runtime,1000)
        self.assertFalse(any(n=='NotifyUnitCure' for n,_ in engine.events))
        hero.no_regen=False
        hero.fake_dead=True
        drive(runtime,1500)
        self.assertFalse(any(n=='NotifyUnitCure' for n,_ in engine.events))
        hero.fake_dead=False
        hero.is_dead=True
        drive(runtime,2000)
        self.assertNotIn(11,engine.towers.structures.inside)
        hero.is_dead=False
        hero.x,hero.z=500,500
        drive(runtime,2266)
        self.assertNotIn(11,engine.towers.structures.inside)

    def test_wells_cannot_be_basic_attack_targets(self):
        engine,_=full_match()
        self.assertIsNone(engine.tower_target(42))


class VictoryTests(unittest.TestCase):
    def lethal(self):
        engine,runtime=full_match()
        stage_lane(engine)
        hero,movement=owner(engine,runtime,34,gap=60)
        # A pre-hit HP fixture keeps base regeneration from overwhelming this solo hero.
        original=engine._apply_health
        def apply(context,victim,*args,**kwargs):
            if victim.guid==34:
                victim.health=1
            return original(context,victim,*args,**kwargs)
        engine._apply_health=apply
        send_attack(engine,movement,34)
        while not engine.match_end.is_gameover and (runtime.last_seen_ms or 0)<5000:
            runtime.advance_to((runtime.last_seen_ms or 0)+66)
        return engine,runtime,movement

    def test_production_input_chase_base_death_and_receiver_order(self):
        engine,runtime,movement=self.lethal()
        end=engine.match_end
        self.assertTrue(end.is_gameover)
        self.assertLess(movement.x,engine.towers.buildings.units[34]['x']+90)
        self.assertTrue(engine.towers.buildings.units[34]['is_dead'])
        rows=[(n,unpack(f)) for _,_,n,f in runtime.journal]
        over=next(v for n,v in rows if n=='NotifyGameOver')
        self.assertEqual(over[:4],[1,None,unit_ref(34),[2]])
        self.assertEqual(over[4]['reason'],1)
        death=next(i for i,(n,v) in enumerate(rows) if n=='NotifyUnitDie' and v[1]==unit_ref(34))
        over_index=next(i for i,(n,_) in enumerate(rows) if n=='NotifyGameOver')
        self.assertLess(death,over_index)
        self.assertFalse(any(n=='NotifyDelUnit' and v[0]==unit_ref(34) for n,v in rows))
        self.assertEqual(runtime.total_tick,end.over_tick)
        self.assertEqual(end.shutdown_deadline,end.over_tick+3000)
        ref=over[2]
        base={34:SimpleNamespace(faction=2,sub_type=61)}[int(ref.data)]
        self.assertEqual(base.faction,over[3][0])

    def test_once_only_shutdown_and_frozen_simulation(self):
        engine,runtime,movement=self.lethal()
        end=engine.match_end
        snapshot=deepcopy((engine.gold_rows(),engine.towers.buildings.hp,engine.towers.frame_count))
        cursor=len(runtime.journal)
        for _ in range(3):
            self.assertFalse(end.kill_base(34,end.over_tick))
        runtime.advance_to(end.shutdown_deadline-1)
        self.assertFalse(end.shutdown)
        runtime.advance_to(end.shutdown_deadline)
        runtime.advance_to(end.shutdown_deadline+1000)
        self.assertEqual(end.shutdown_count,1)
        self.assertEqual(snapshot,(engine.gold_rows(),engine.towers.buildings.hp,engine.towers.frame_count))
        self.assertEqual(runtime.drain(cursor,1,11)[1],[])

    def test_concurrent_candidates_and_independent_recipient_cursors(self):
        engine,runtime,movement=self.lethal()
        end=engine.match_end
        with ThreadPoolExecutor(4) as pool:
            outcomes=list(pool.map(lambda guid:end.kill_base(guid,end.over_tick),[27,34]*8))
        self.assertFalse(any(outcomes))
        left=runtime.drain(0,1,11)
        right=runtime.drain(0,2,16)
        self.assertEqual(sum(n=='NotifyGameOver' for n,_ in left[1]),1)
        self.assertEqual(sum(n=='NotifyGameOver' for n,_ in right[1]),1)
        self.assertEqual(runtime.drain(left[0],1,11)[1],[])

    def test_base_regen_and_source_reduction(self):
        engine,runtime=full_match()
        buildings=engine.towers.buildings
        buildings.hp[27]=10000
        buildings.hp[34]=10000
        engine.towers.structures.regen(500)
        self.assertEqual((buildings.hp[27],buildings.hp[34]),(10050,10050))
        self.assertAlmostEqual(engine.towers.damage_reduce(27,0),.16)
        self.assertAlmostEqual(engine.towers.damage_reduce(34,0),.2)

    def test_foreign_base_and_invalid_clocks(self):
        engine,_=full_match()
        for guid,tick in ((True,0),(42,0),(34,-1),(34,True)):
            with self.assertRaises(ValueError):
                engine.match_end.kill_base(guid,tick)

    def test_production_world_owns_objectives_and_results_win_mapping(self):
        start,startup,session,hall=moving_session()
        engine=startup.world.combat
        self.assertEqual(set(engine.towers.spells)-set(FIXTURE.full_match()[0].towers.spells),{27,34,41,42})
        self.assertIs(engine.towers.structures.combat,engine)
        end=start.match_end
        self.assertTrue(end.kill_base(34,0))
        result=end.result
        self.assertEqual(result['failed_faction'],[2])
        self.assertEqual(result['reason'],1)
        self.assertTrue(result['hero_data'][session.member_guid.decode()]['is_win'])
        self.assertFalse(start.receive(intent(),session,hall)[0]['applied'])

    def test_cleanup_releases_structure_state(self):
        engine,_=full_match()
        structures=engine.towers.structures
        engine.close()
        self.assertTrue(structures.closed)
        self.assertFalse(structures.remaining or structures.protected or structures.inside)

    def test_two_human_lethal_candidates_produce_one_base_outcome(self):
        engine,runtime=full_match()
        stage_lane(engine)
        target=engine.tower_target(34)
        movements=[]
        for guid in (11,12):
            hero=engine.heroes[guid]
            hero.human=True
            hero.x,hero.z=target.x+40,target.z
            movement=Movement(guid,hero.actor_guid,hero.x,hero.z,36)
            engine.attacks.bind_owner(movement)
            runtime.register_lane(movement,1)
            movements.append(movement)
        original=engine._apply_health
        def apply(context,victim,*args,**kwargs):
            if victim.guid==34:
                victim.health=1
            return original(context,victim,*args,**kwargs)
        engine._apply_health=apply
        with ThreadPoolExecutor(2) as pool:
            queued=list(pool.map(lambda movement:send_attack(engine,movement,34),movements))
        self.assertTrue(all(row['queued'] for row in queued))
        drive(runtime,1000)
        self.assertEqual(sum(n=='NotifyGameOver' for _,_,n,_ in runtime.journal),1)
        deaths=[unpack(f) for _,n,f in engine.towers.buildings.events
                if n=='NotifyUnitDie' and unpack(f)[1]==unit_ref(34)]
        banners=[unpack(f) for _,n,f in engine.towers.buildings.events
                 if n=='NotifyUIKillTowerEvent' and unpack(f)[1]==unit_ref(34)]
        self.assertEqual((len(deaths),len(banners)),(1,1))

    def test_real_melee_result_payload_hall_return_and_fresh_allocation(self):
        import tempfile
        from server.dev_gateway.tests import test_match_end as hall_tests
        from server.dev_gateway.tests.test_hall import request
        from server.dev_gateway.tests.test_match import ARGS,params
        from server.combat_gateway.match_end import ResultContext,build_result
        start,startup,session,hall=moving_session()
        engine=startup.world.combat
        runtime=start.runtime
        drive(runtime,14000)
        stage_lane(engine)
        target=engine.tower_target(34)
        movement=start.movement
        movement.x,movement.z=target.x+40,target.z
        if movement.mapper is not None:
            movement.mapper.x,movement.mapper.z=movement.x,movement.z
        original=engine._apply_health
        def apply(context,victim,*args,**kwargs):
            if victim.guid==34:
                victim.health=1
            return original(context,victim,*args,**kwargs)
        engine._apply_health=apply
        with tempfile.TemporaryDirectory() as path:
            result_hall,sent=hall_tests.HallMatchEndTests().hall(path)
            old=result_hall.allocations.current
            context=ResultContext.capture(session)
            context.map_guid=old.map_guid
            engine.match_end.build_result=lambda tick,faction:build_result(context,tick,faction,0)
            engine.match_end.map_guid=old.map_guid
            self.assertTrue(start.receive(attack(movement,SimpleNamespace(guid=34)),session,hall)[0]['queued'])
            tick=14000
            while not engine.match_end.is_gameover and tick<17000:
                tick+=66
                start.update(session,hall,tick)
            result=engine.match_end.result
            self.assertEqual((result['reason'],result['failed_faction']),(1,[2]))
            self.assertEqual(len(result['hero_data']),10)
            self.assertTrue(result['hero_data'][session.member_guid.decode()]['is_win'])
            self.assertTrue(result_hall.match_results.game_over(old.map_guid,result))
            result_hall.request(request('GetCombatGameOverInfo',{'map_guid':old.map_guid,'cb_id':'base-proof'}))
            def decoded(value):
                if isinstance(value,bytes):
                    return value.decode('utf-8')
                if isinstance(value,dict):
                    return {decoded(k):decoded(v) for k,v in value.items()}
                if isinstance(value,(list,tuple)):
                    return [decoded(v) for v in value]
                return value
            self.assertEqual(params(sent[-1]),{'combat_info':decoded(result),'cb_id':'base-proof'})
            runtime.advance_to(engine.match_end.shutdown_deadline)
            self.assertTrue(engine.match_end.shutdown)
            result_hall.match_results.combat_shutdown(old.map_guid)
            result_hall.request(request('LeaveCombatGame',{'is_play_again':False}))
            result_hall.request(request('RequestMatch',{'match_id':6,'match_args':ARGS}))
            fresh=result_hall.allocations.current
            self.assertIsNot(fresh,old)
            self.assertNotEqual(fresh.map_guid,old.map_guid)
            self.assertEqual(result_hall.allocations.generation,2)


if __name__=='__main__':
    unittest.main()
