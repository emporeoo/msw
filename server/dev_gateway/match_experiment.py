"""Hall-side vs-computer match flow up to the combat handoff; no combat service."""
from dataclasses import asdict

import msgpack

from .activities import player_callback
from .framing import Frame
from .protocol import bytes_field
from .allocation import Allocations
from .matchmaking import SUCC, MatchRequests, decode_match_request
from .player import PLAYER_ENTITY_ID
from .practice import PracticeExperiment
from .room import TEAM_OK, Teams

PLAYER_GUID = PLAYER_ENTITY_ID.hex()
# Ordered response stages; each enables one more source-traced callback group.
STAGES = ('passive', 'team', 'request', 'confirm', 'handoff')


def team_enter_result(team):
    return player_callback('team_EnterTeamResult', {'ret': TEAM_OK, 'err_msg': '', 'group_data': team.pack()})


def team_leave_result(group_guid):
    return player_callback('team_LeaveTeamResult', {'ret': TEAM_OK, 'group_guid': group_guid, 'extra_info': {}})


def request_match_result(request, estimated_time=0):
    # MatchProto type 3 (vs computer): need_match=True, need_confirm=True.
    return player_callback('RequestMatchResult', {
        'ret': SUCC, 'match_id': request.match_id, 'leader_guid': request.leader_guid, 'err_msg': '',
        'estimated_time': estimated_time, 'need_match': True, 'need_confirm': True, 'params': {}})


def cancel_match_result():
    return player_callback('CancelMatchResult', {'ret': SUCC, 'reason': 0})


def match_success(allocation):
    # start_tick is only logged by the client.
    return player_callback('MatchSuccess', {'map_guid': allocation.map_guid, 'start_tick': 0,
                                            'confirm_info': allocation.confirm_info()})


def confirm_match_result(guid, map_guid):
    return player_callback('ConfirmMatchResult', {'ret': SUCC, 'confirm_player': guid, 'map_guid': map_guid})


def combat_game_start(allocation):
    # The client's framework packs Python 2 str as msgpack bin and unpacks with
    # encoding='utf-8', so only bin yields str. gate_ip reaches native asiocore
    # connect(); sent as msgpack str it arrived as unicode and the client aborted
    # (attempt handoff-02). Keys stay msgpack str like every proven callback.
    info = allocation.endpoint.combat_info()
    info['gate_ip'] = info['gate_ip'].encode('ascii')
    frame = player_callback('CombatGameStart', {})
    parameters = msgpack.packb({'combat_info': info}, use_bin_type=True)
    return Frame(frame.method_index, frame.payload[:-len(bytes_field(4, b'\x80'))] + bytes_field(4, parameters))


class MatchExperiment(PracticeExperiment):
    stage = 'passive'
    endpoint = None

    def __init__(self, *args):
        super().__init__(*args)
        self.teams = Teams()
        self.match_requests = MatchRequests()
        self.allocations = Allocations(self.endpoint)
        self.match_log = []

    def enabled(self, stage):
        return STAGES.index(self.stage) >= STAGES.index(stage)

    def snapshot(self):
        allocation = self.allocations.current
        return dict(stage=self.stage,
            team=self.teams.current.pack() if self.teams.current else None,
            match_request=asdict(self.match_requests.current) if self.match_requests.current else None,
            allocation=None if allocation is None else dict(map_guid=allocation.map_guid,
                match_id=allocation.match_id, group_guid=allocation.group_guid, humans=allocation.humans,
                confirmed=sorted(allocation.confirmed), state=allocation.state,
                combat_info=allocation.endpoint.combat_info(), combat_name=allocation.endpoint.combat_name),
            persisted=False)

    def reply(self, name, frame, request_order, **values):
        self.transmit('match_response', frame, response=name, request_order=request_order,
                      entity_id_hex=PLAYER_GUID, **values)
        self.match_log.append(dict(response=name, request_order=request_order))

    def request(self, frame):
        if self.flow.state != 'PLAYER_PROMOTION_SENT':
            return super().request(frame)
        match = decode_match_request(frame)
        result = super().request(frame)
        if match is None:
            return result
        name, parameters = match
        order = len(self.requests)  # HallExperiment's ordered request catalogue
        self.emit('match_request', method=name, parameters=parameters, request_order=order,
                  response_stage=self.stage)
        self.match_log.append(dict(request=name, request_order=order, parameters=parameters))
        if name == 'team_CreateTeam' and self.enabled('team'):
            team = self.teams.create(self.player, PLAYER_GUID, parameters['mode_id'], parameters['invite_list'])
            self.reply('team_EnterTeamResult', team_enter_result(team), order, group_guid=team.guid)
        elif name == 'team_LeaveTeam' and self.enabled('team'):
            team = self.teams.leave(PLAYER_GUID, parameters['group_guid'])
            self.match_requests.close()
            self.allocations.close()
            self.reply('team_LeaveTeamResult', team_leave_result(team.guid), order)
        elif name == 'RequestMatch' and self.enabled('request'):
            request, new = self.match_requests.request(self.teams.current, PLAYER_GUID,
                                                 parameters['match_id'], parameters['match_args'])
            self.reply('RequestMatchResult', request_match_result(request), order, duplicate=not new)
            if new and self.enabled('confirm'):
                allocation = self.allocations.allocate(self.match_requests.matched(), self.teams.current)
                self.reply('MatchSuccess', match_success(allocation), order, map_guid=allocation.map_guid)
        elif name == 'CancelMatch' and self.enabled('request'):
            self.match_requests.cancel(PLAYER_GUID)
            self.reply('CancelMatchResult', cancel_match_result(), order)
        elif name == 'ConfirmMatch' and self.enabled('confirm'):
            allocation = self.allocations.current
            if allocation is None:
                raise ValueError('ConfirmMatch without an allocation')
            complete = allocation.confirm(PLAYER_GUID, parameters['map'])
            self.reply('ConfirmMatchResult', confirm_match_result(PLAYER_GUID, allocation.map_guid), order)
            if complete and self.enabled('handoff'):
                self.allocations.handed_off()
                self.reply('CombatGameStart', combat_game_start(allocation), order,
                           combat_info=allocation.endpoint.combat_info())
        self.save('match_state.json', dict(self.snapshot(), log=self.match_log))
        return result

    def close(self):
        super().close()
        self.teams.close()
        self.match_requests.close()
        self.allocations.close()
        self.save('match_state.json', dict(self.snapshot(), log=self.match_log, cleanup='connection_closed'))
