"""Owner-authorized successors, v2 (7I-2 correction F1/F2); v1 is preserved in the phase
checkpoints. Historical test sources and seals stay untouched."""
from collections import Counter
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from server.combat_gateway.gateway import CombatGateway
from server.combat_gateway.tests.test_movement import moving_session
from server.combat_gateway.tests import test_phase7g2b_economy as economy_tests
from server.combat_gateway.tests import test_phase7g2a_runtime as runtime_tests
from server.combat_gateway.tests.test_phase7g2a_runtime import paired, clock, runtime_of
from server.combat_gateway.tower_combat import TowerCombat

ROOT=Path(__file__).resolve().parents[3]
PHASE=ROOT/'analysis/phase7i2-structure-victory'
JOURNAL_SINGLE=runtime_tests.JournalTests.test_single_session_frames_match_the_sealed_prechange_bytes
JOURNAL_PAIRED=runtime_tests.JournalTests.test_paired_frames_match_the_sealed_prechange_bytes
REGEN_ORIGINALS={name:getattr(economy_tests.RegenTests,name) for name in (
    'test_partial_health_uses_delta_over_5000','test_death_energy_caps_regen',
    'test_mana_and_energy_regenerate','test_regen_emits_no_notifications')}


def successor_streams(test):
    spec=importlib.util.spec_from_file_location('i2_successor_golden_v2',PHASE/'golden_structures_v2.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    test.assertEqual(module.encoded(),(PHASE/'golden_structures_v2.json').read_bytes())


def isolated_regen(test, method):
    original=economy_tests.economy_session
    def outside_well():
        start,combat,session,hall=original()
        for hero in combat.heroes.values():
            hero.x=hero.z=0
        for lane in combat.runtime.lanes.values():
            lane.movement.x=lane.movement.z=0
            if lane.movement.mapper is not None:
                lane.movement.mapper.x=lane.movement.mapper.z=0
        return start,combat,session,hall
    with patch.object(economy_tests,'economy_session',outside_well):
        REGEN_ORIGINALS[method](test)


class SuccessorTests(unittest.TestCase):
    def test_capture_cadence_with_structure_notices_v2(self):
        outputs=[]
        for prior_events in (0,10000):
            start,_,session,hall=moving_session()
            saves,frames=[],[]
            gateway=CombatGateway('127.0.0.1',0,hall,lambda name,**kw:dict(event=name,**kw),
                lambda name,value:saves.append((name,deepcopy(value))))
            gateway.sessions.current=session
            gateway.stop_reason='gameplay_active'
            with patch('server.combat_gateway.gateway.time.monotonic',return_value=0):
                for _ in range(prior_events):
                    gateway.event('old_capture')
            start.wall_start_ms=123000
            gateway.send=lambda name,frame:frames.append((name,frame.encode()))
            for tick in range(10,5010,10):
                with patch('server.combat_gateway.gateway.time.monotonic_ns',return_value=tick*1000000), \
                     patch('server.combat_gateway.gateway.time.monotonic',return_value=tick/1000):
                    gateway.update_gameplay()
            states=[v for n,v in saves if n=='gameplay.json']
            self.assertEqual(len(states),5)
            self.assertTrue(all(b['total_tick']-a['total_tick']>=1000 for a,b in zip(states,states[1:])))
            gateway.disconnect('test_cleanup')
            self.assertEqual(saves[-1][1]['total_tick'],5000)
            self.assertEqual(len(frames),70)
            counts=Counter(n for n,_ in frames)
            self.assertEqual(counts['NotifyAddImmune'],28)
            self.assertEqual(counts['NotifyAddBuff'],26)
            self.assertEqual(counts['NotifyQuanshuiStatus'],10)
            outputs.append(frames)
        self.assertEqual(outputs[0],outputs[1])

    def test_single_stream_successor_and_isolated_history_v2(self):
        with patch.object(TowerCombat,'start_objectives',return_value=None):
            JOURNAL_SINGLE(self)
        successor_streams(self)

    def test_paired_stream_successor_and_isolated_history_v2(self):
        with patch.object(TowerCombat,'start_objectives',return_value=None):
            JOURNAL_PAIRED(self)
        successor_streams(self)

    def test_recipient_isolation_with_global_structure_notices_v2(self):
        shared,gateways,_,logs=paired()
        for gateway in gateways:
            with clock(1000):
                gateway.update_gameplay()
        for log in logs:
            self.assertEqual([v for name,_,v in log if name=='NotifySetParentTile'],[])
        runtime=runtime_of(gateways[0])
        _,mine=runtime.drain(0,1,11)
        _,theirs=runtime.drain(0,1,12)
        _,other=runtime.drain(0,2,16)
        self.assertEqual(Counter(n for n,_ in mine),dict(NotifyTickTimeSync=1,
            NotifyPosToAllList=1,NotifyAddImmune=28,NotifyAddBuff=26,NotifyQuanshuiStatus=10))
        self.assertEqual(Counter(n for n,_ in theirs),Counter(n for n,_ in mine))
        self.assertEqual(Counter(n for n,_ in other),dict(NotifyTickTimeSync=1,
            NotifyAddImmune=28,NotifyAddBuff=26,NotifyQuanshuiStatus=10))
        for name in ('NotifyAddImmune','NotifyAddBuff','NotifyQuanshuiStatus','NotifyTickTimeSync'):
            self.assertEqual([f.encode() for n,f in mine if n==name],
                             [f.encode() for n,f in other if n==name])
        positions=[(scope,n) for _,scope,n,_ in runtime.journal if n=='NotifyPosToAllList']
        self.assertEqual({scope for scope,_ in positions},{('RECIPIENT',11),('RECIPIENT',12)})

    def test_passive_health_regen_outside_well_v2(self):
        isolated_regen(self,'test_partial_health_uses_delta_over_5000')

    def test_passive_death_energy_outside_well_v2(self):
        isolated_regen(self,'test_death_energy_caps_regen')

    def test_passive_resource_regen_outside_well_v2(self):
        isolated_regen(self,'test_mana_and_energy_regenerate')

    def test_passive_regen_silent_outside_well_v2(self):
        isolated_regen(self,'test_regen_emits_no_notifications')


if __name__=='__main__':
    unittest.main()
