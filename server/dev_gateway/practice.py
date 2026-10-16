"""One client's original local Hero Training bootstrap and hall bookkeeping."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path

import msgpack

from .accounts import PersistentHallExperiment
from .activities import rpc_index
from .player import PLAYER_ENTITY_ID
from .protocol import decode

CATALOGUE = json.loads(Path(__file__).with_name('practice_catalogue.json').read_text())
METHODS = {rpc_index(n): n for n in ('StartLocalGame', 'LeaveCombatGame')}


def decode_practice_request(frame, entity_id=PLAYER_ENTITY_ID):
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
        raise ValueError('practice parameters must be a map')
    parameters = {k.decode('ascii') if isinstance(k, bytes) else k: v for k, v in parameters.items()}
    if name == 'StartLocalGame':
        if parameters:
            raise ValueError('StartLocalGame requires an empty map; mode is not reported')
    elif set(parameters) != {'is_play_again'} or type(parameters['is_play_again']) is not bool:
        raise ValueError('LeaveCombatGame requires boolean is_play_again')
    return name, parameters


@dataclass(frozen=True)
class LocalPracticeSession:
    session_id: int
    aid: int
    role_guid: int
    state: str = 'LOCAL_REPORTED'


class PracticeSessions:
    def __init__(self):
        self.current = None
        self.generation = 0

    def start(self, player):
        if self.current:
            if (self.current.aid, self.current.role_guid) != (player.aid, player.role_guid):
                raise ValueError('practice session belongs to another player')
            return self.current
        self.generation += 1
        # The empty RPC proves local entry, but contains no mode, map or hero ID.
        self.current = LocalPracticeSession(self.generation, player.aid, player.role_guid)
        return self.current

    def leave(self, player):
        if self.current and (self.current.aid, self.current.role_guid) != (player.aid, player.role_guid):
            raise ValueError('practice session belongs to another player')
        self.current = None

    def close(self):
        self.current = None


class PracticeExperiment(PersistentHallExperiment):
    def __init__(self, *args):
        super().__init__(*args)
        self.practice = PracticeSessions()

    def make_profile(self):
        profile = super().make_profile()
        profile['open_heroes'] = list(CATALOGUE['open_heroes'])
        return profile

    def request(self, frame):
        if self.flow.state != 'PLAYER_PROMOTION_SENT':
            return super().request(frame)
        request = decode_practice_request(frame,self.player_entity_id)
        result = super().request(frame)
        if request:
            name, parameters = request
            if name == 'StartLocalGame':
                self.practice.start(self.player)
            else:
                self.practice.leave(self.player)
            state = asdict(self.practice.current) if self.practice.current else None
            self.emit('practice_notification', method=name, parameters=parameters, session=state,
                      response_required=False, response_sent=False)
            self.save('practice_session.json', dict(current=state, generation=self.practice.generation,
                mode_reported_by_rpc=False, state_owner='local client; server records lifecycle only'))
        return result

    def close(self):
        self.practice.close()
        self.save('practice_session.json', dict(current=None, generation=self.practice.generation,
            cleanup='connection_closed', mode_reported_by_rpc=False))
