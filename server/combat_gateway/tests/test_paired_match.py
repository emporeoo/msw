import copy
from queue import SimpleQueue
from types import SimpleNamespace
import unittest

import msgpack

from server.combat_gateway.battle_bootstrap import BattleBootstrap
from server.combat_gateway.hero_select import HeroSelection, notify_frame
from server.combat_gateway.movement import Movement
from server.combat_gateway.paired_match import PairedMatch
from server.combat_gateway.session import Sessions, connect_request
from server.combat_gateway.tests.test_combat import connect_frame, login_frame
from server.combat_gateway.tests.test_movement import intent
from server.combat_gateway.rpc import player_login, session_callback
from server.combat_gateway.tests.test_selection_accept import unpack
from server.dev_gateway.allocation import Allocation, CombatEndpoint
from server.dev_gateway.framing import Frame
from server.persistence.guests import GuestPlayer, initial_profile


def pair():
    shared = PairedMatch()
    halls, callbacks, replies = [], [], []
    for index, entity in enumerate(shared.entity_ids):
        team = SimpleNamespace(guid='team%d'%index, match_id=6, mode_id=121,
            members=[dict(guid=entity.hex(), slot=0, is_robot=False)])
        allocation = Allocation('map%d'%index,6,team.guid,[entity.hex()],
                                CombatEndpoint(1,'127.0.0.1',22105+index*10))
        sent, queue = [], SimpleQueue()
        allocations = SimpleNamespace(current=allocation)
        def handed_off(allocation=allocation):
            if allocation.state != 'ALLOCATED':
                raise ValueError('not confirmed')
            allocation.state = 'HANDED_OFF'
        allocations.handed_off = handed_off
        hall = SimpleNamespace(player_entity_id=entity, shared_match=shared,
            teams=SimpleNamespace(current=team),allocations=allocations,
            match_requests=SimpleNamespace(current=SimpleNamespace(group_guid=team.guid,
                match_id=6,state='MATCHED')),
            player=GuestPlayer(2+index,2+index,4,initial_profile()),
            reply=lambda *args,_sent=sent,**kwargs:_sent.append((args,kwargs)))
        shared.register_hall(hall,queue.put)
        halls.append(hall)
        callbacks.append(queue)
        replies.append(sent)
    return shared,halls,callbacks,replies


def confirmed_pair():
    shared,halls,callbacks,replies = pair()
    for hall in halls:
        shared.match_requested(hall,1)
    for hall in halls:
        shared.confirm(hall,hall.allocations.current.map_guid,2)
    for queue in callbacks:
        while not queue.empty():
            queue.get()()
    return shared,halls,replies


def selecting_pair():
    shared,halls,_ = confirmed_pair()
    gateways = []
    for hall in halls:
        sessions = Sessions(hall)
        session = sessions.connect(connect_request(connect_frame(entityid=hall.player_entity_id),
                                                   hall.player_entity_id))
        session_callback(session,100)
        session.state = 'SESSION_SENT'
        player_login(login_frame(session,entity_id=hall.player_entity_id),session)
        battle = BattleBootstrap.create(session,hall)
        shared.fill_roster(battle)
        battle.sent(session)
        selection = HeroSelection.create(session,hall)
        selection.sent(session)
        selection.enter_waiting(session,hall)
        sent = []
        gateway = SimpleNamespace(hall=hall,sessions=sessions,sent=sent,
            send_local=lambda name,frame,_sent=sent:_sent.append((name,unpack(frame))))
        shared.register_gateway(gateway)
        gateways.append(gateway)
    for gateway in gateways:
        gateway.sessions.current.selection.start_select(gateway.sessions.current,gateway.hall,100)
    return shared,gateways


class PairedMatchTests(unittest.TestCase):
    def test_two_actual_requests_and_confirmations_required(self):
        shared,halls,callbacks,replies = pair()
        shared.match_requested(halls[0],1)
        self.assertTrue(all(q.empty() for q in callbacks))
        shared.match_requested(halls[1],2)
        self.assertEqual(halls[0].allocations.current.map_guid,halls[1].allocations.current.map_guid)
        shared.confirm(halls[0],'map0',3)
        self.assertEqual(halls[1].allocations.current.state,'CONFIRMING')
        shared.confirm(halls[1],'map0',4)
        self.assertTrue(all(h.allocations.current.state=='HANDED_OFF' for h in halls))
        with self.assertRaises(ValueError):
            shared.confirm(halls[1],'map0',5)

    def test_cloned_backend_player_rejected(self):
        shared,halls,_,_ = pair()
        halls[1].player = copy.deepcopy(halls[0].player)
        shared.match_requested(halls[0],1)
        with self.assertRaises(ValueError):
            shared.match_requested(halls[1],2)

    def test_two_identity_callbacks_bootstraps_and_canonical_ai(self):
        shared,gateways = selecting_pair()
        sessions = [g.sessions.current for g in gateways]
        self.assertNotEqual(sessions[0].entity_id,sessions[1].entity_id)
        self.assertNotEqual(sessions[0].player.role_guid,sessions[1].player.role_guid)
        a,b = [s.bootstrap.game_info[b'mem'] for s in sessions]
        self.assertEqual(a,b)
        self.assertEqual([m[28] for m in a if m[4]==1],[2,3])
        self.assertEqual(sum(m[4]==2 for m in a),8)
        self.assertIsNot(a[1],b[1])
        with self.assertRaises(ValueError):
            player_login(login_frame(sessions[1],entity_id=sessions[0].entity_id),sessions[1])

    def test_selection_replicates_original_byte_keys_and_rejects_other_human(self):
        shared,gateways = selecting_pair()
        first,second = gateways
        session = first.sessions.current
        selection = session.selection
        member = selection.members[session.member_guid]
        member[7],member[6],member[12] = 1001,2,{}
        shared.sent(first,'NotifyConfirmSelectHero',selection.member_update(member,1406))
        shared.flush(second)
        other = second.sessions.current.selection.members[session.member_guid]
        self.assertEqual((other[7],other[6]),(1001,2))
        self.assertEqual(second.sent[-1][0],'NotifyConfirmSelectHero')
        with self.assertRaises(ValueError):
            frame = notify_frame(second.sessions.current.member_guid,1005,False,1452)
            selection.receive(Frame(7,frame.payload),
                              session,first.hall,101,True)

    def test_owned_unit_input_and_cross_unit_rejection(self):
        a,b = Movement(11,1,0,0,36),Movement(12,2,0,0,36)
        a.receive(intent(unit=msgpack.ExtType(43,b'11'),data=[0,0]),0)
        b.receive(intent(unit=msgpack.ExtType(43,b'12'),data=[15708,0]),0)
        with self.assertRaises(ValueError):
            b.receive(intent(unit=msgpack.ExtType(43,b'11')),1)
        a.update(100,100,100)
        b.update(100,100,100)
        self.assertGreater(a.x,0)
        self.assertGreater(b.z,0)
        self.assertAlmostEqual(b.x,0,places=4)

    def test_replication_waits_for_peer_gameplay_then_fans_out_once(self):
        shared,gateways = selecting_pair()
        first,second = gateways
        frame = notify_frame([[11,0,[10,20,1],100,0]],12)
        shared.sent(first,'NotifyPosToAllList',frame)
        shared.flush(second)
        self.assertFalse(second.sent)
        second.sessions.current.gameplay = SimpleNamespace(loop=object())
        shared.flush(second)
        shared.flush(second)
        self.assertEqual(second.sent,[('NotifyPosToAllList',unpack(frame))])
        self.assertFalse(first.sent)

    def test_loading_completion_is_not_downgraded_by_late_progress(self):
        shared,gateways = selecting_pair()
        first,second = gateways
        guid = first.sessions.current.member_guid
        second.sessions.current.loading = SimpleNamespace(progress={guid:100})
        shared.loaded(first)
        shared.sent(first,'NotifyLoadingPercent',notify_frame(guid,80,227))
        shared.flush(second)
        self.assertEqual(second.sessions.current.loading.progress[guid],100)

    def test_backlog_closes_only_slow_recipient(self):
        shared,gateways = selecting_pair()
        first,second = gateways
        frame = notify_frame([[11,None,[0,0,1],100,0]],12)
        for _ in range(257):
            shared.sent(first,'NotifyPosToAllList',frame)
        self.assertEqual(shared.failed,{second.hall.player_entity_id})
        shared.flush(first)
        with self.assertRaises(ValueError):
            shared.flush(second)

    def test_disconnect_keeps_peer_and_emits_final_stop(self):
        shared,gateways = selecting_pair()
        first,second = gateways
        shared.gameplay_clock(100)
        first.sessions.current.gameplay = SimpleNamespace(movement=Movement(11,1,5,6,36))
        second.sessions.current.gameplay = SimpleNamespace(loop=object())
        shared.disconnect_gateway(first,first.sessions.current)
        shared.flush(second)
        self.assertEqual(list(shared.gateways),[second.hall.player_entity_id])
        self.assertEqual(second.sent[-1][1][0][0][:3],[11,None,[50,60,1]])
        shared.disconnect_gateway(first,first.sessions.current)
        self.assertEqual(len(second.sent),1)

    def test_shared_epoch_is_stable_across_clients(self):
        shared = PairedMatch()
        self.assertEqual(shared.gameplay_clock(100),shared.gameplay_clock(200))
        self.assertEqual(shared.final_prepare_time(100),shared.final_prepare_time(200))


if __name__ == '__main__':
    unittest.main()
