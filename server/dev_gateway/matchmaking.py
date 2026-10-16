"""Decode hall match requests and keep one in-memory match request (no queue service)."""
from dataclasses import dataclass

import msgpack

from .activities import rpc_index
from .player import PLAYER_ENTITY_ID
from .protocol import decode

SUCC = 0  # EMatchReturnCode.SUCC
REQUESTS = ('team_CreateTeam', 'team_LeaveTeam', 'RequestMatch', 'CancelMatch', 'ConfirmMatch')
METHODS = {rpc_index(n): n for n in REQUESTS}


def text(value):
    return value.decode('utf8') if isinstance(value, bytes) else value


def plain(value):
    if isinstance(value, dict):
        return {text(k): plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return text(value)


def decode_match_request(frame, entity_id=PLAYER_ENTITY_ID):
    """Return (name, parameters) for an audited match RPC on the player, else None."""
    if frame.method_index != 3:
        return None
    fields = decode(frame.payload, 'EntityMessage')
    if fields.get('id') != entity_id:
        return None
    name = METHODS.get(fields.get('method', {}).get('index'))
    if name is None:
        return None
    raw = fields.get('parameters', b'')
    parameters = msgpack.unpackb(raw, raw=True, strict_map_key=False) if raw else {}
    if type(parameters) is not dict:
        raise ValueError(name + ' parameters must be a map')
    parameters = plain(parameters)
    expected = {'team_CreateTeam': {'mode_id', 'invite_list'}, 'team_LeaveTeam': {'group_guid'},
                'RequestMatch': {'match_id', 'match_args'}, 'CancelMatch': set(),
                'ConfirmMatch': {'map'}}[name]
    if set(parameters) != expected:
        raise ValueError(name + ' parameters differ from the traced source call')
    if name == 'team_CreateTeam' and (type(parameters['mode_id']) is not int or type(parameters['invite_list']) is not list):
        raise ValueError('team_CreateTeam requires integer mode_id and list invite_list')
    if name == 'RequestMatch':
        args = parameters['match_args']
        if type(parameters['match_id']) is not int or type(args) is not dict:
            raise ValueError('RequestMatch requires integer match_id and map match_args')
        # PackSettingToMatch always adds these three keys.
        if not {'version', 'combat_setting', 'match_setting'} <= set(args):
            raise ValueError('RequestMatch match_args lacks PackSettingToMatch keys')
    if name in ('ConfirmMatch', 'team_LeaveTeam') and type(next(iter(parameters.values()))) is not str:
        raise ValueError(name + ' requires a string guid')
    return name, parameters


@dataclass
class MatchRequest:
    request_id: int
    match_id: int
    group_guid: str
    leader_guid: str
    match_args: dict
    state: str = 'MATCHING'


class MatchRequests:
    """One leader's request; need_match/need_confirm come from MatchProto type 3."""

    def __init__(self):
        self.current = None
        self.generation = 0

    def request(self, team, guid, match_id, match_args):
        if team is None or team.leader_guid != guid:
            raise ValueError('RequestMatch requires the requester to lead a current team')
        if match_id != team.match_id:
            raise ValueError('RequestMatch match_id differs from the team mode')
        if self.current and self.current.state != 'CANCELLED':
            if (self.current.match_id, self.current.group_guid) != (match_id, team.guid):
                raise ValueError('another match request is active')
            return self.current, False
        self.generation += 1
        self.current = MatchRequest(self.generation, match_id, team.guid, guid, match_args)
        return self.current, True

    def cancel(self, guid):
        if self.current is None or self.current.leader_guid != guid or self.current.state != 'MATCHING':
            return None
        self.current.state = 'CANCELLED'
        cancelled, self.current = self.current, None
        return cancelled

    def matched(self):
        if self.current is None or self.current.state != 'MATCHING':
            raise ValueError('no active match request to complete')
        self.current.state = 'MATCHED'
        return self.current

    def close(self):
        self.current = None
