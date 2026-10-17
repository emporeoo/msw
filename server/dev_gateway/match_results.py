"""Project-owned transient hall billing; no settlement or persistence."""
from copy import deepcopy

import msgpack

from .activities import player_callback, rpc_index
from .matchmaking import plain
from .protocol import decode

METHODS = {rpc_index(name): name for name in ('GetCombatGameOverInfo', 'LeaveCombatGame')}


class MatchResults:
    def __init__(self, hall):
        self.hall = hall
        self.map_guid = None
        self.result = None
        self.state = 'IDLE'
        self.shutdown = False
        self.left = False

    def loaded(self, allocation):
        if allocation is not self.hall.allocations.current or allocation.state != 'HANDED_OFF':
            raise ValueError('loaded callback has no current handoff')
        if self.state not in ('IDLE', 'RELEASED', 'PLAYING'):
            raise ValueError('previous match still owns hall results')
        self.map_guid = allocation.map_guid
        self.state = 'PLAYING'
        self.result = None
        self.shutdown = self.left = False

    def game_over(self, map_guid, result):
        allocation = self.hall.allocations.current
        if allocation is None or map_guid != allocation.map_guid or map_guid != self.map_guid:
            raise ValueError('stale or foreign hall game over')
        if self.state != 'PLAYING':
            if self.result == result:
                return False
            raise ValueError('hall game over does not follow loaded match')
        if result.get('map_guid') != map_guid or result.get('match_id') != allocation.match_id:
            raise ValueError('result allocation mismatch')
        self.result = deepcopy(result)
        self.state = 'BILLING'
        self.hall.reply('CombatServiceCombatGameOver', player_callback('CombatServiceCombatGameOver',
                        {'map': map_guid}), 0, map_guid=map_guid)
        return True

    def combat_shutdown(self, map_guid):
        if map_guid != self.map_guid or self.result is None:
            raise ValueError('shutdown without hall result')
        self.shutdown = True
        self.state = 'FINISHED'
        self._release()

    def _release(self):
        if self.shutdown and self.left:
            allocation = self.hall.allocations.current
            if allocation is not None and allocation.map_guid != self.map_guid:
                raise ValueError('cannot release a newer allocation')
            self.hall.allocations.close()
            self.hall.match_requests.close()
            self.state = 'RELEASED'

    def request(self, frame):
        if frame.method_index != 3:
            return False
        fields = decode(frame.payload, 'EntityMessage')
        name = METHODS.get(fields.get('method', {}).get('index'))
        if name is None:
            return False
        if fields.get('id') != self.hall.player_entity_id:
            raise ValueError('foreign hall result owner')
        params = plain(msgpack.unpackb(fields.get('parameters', b''), raw=True, strict_map_key=False))
        if type(params) is not dict:
            raise ValueError('invalid result parameters')
        if name == 'GetCombatGameOverInfo':
            if (set(params) != {'map_guid', 'cb_id'} or type(params['map_guid']) is not str
                    or type(params['cb_id']) is not str or params['map_guid'] != self.map_guid
                    or self.result is None):
                raise ValueError('stale, foreign or malformed result query')
            self.hall.reply('GetCombatInfoResult', player_callback('GetCombatInfoResult',
                {'combat_info': deepcopy(self.result), 'cb_id': params['cb_id']}), 0)
        else:
            if set(params) != {'is_play_again'} or type(params['is_play_again']) is not bool or self.result is None:
                raise ValueError('LeaveCombatGame requires an ended current match')
            if self.left:
                return True
            self.left = True
            self._release()
        self.hall.emit('match_end_request', method=name, map_guid=self.map_guid, state=self.state)
        return True
