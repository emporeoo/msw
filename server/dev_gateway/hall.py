"""Bounded hall observation and only proven bootstrap responses."""
import time

import msgpack

from .activities import empty_hall_activities, player_callback, rpc_index
from .player import PLAYER_ENTITY_ID
from .protocol import decode
from .success_experiment import LoginSuccessExperiment

REQUEST_NAMES = ('GetHallActs', 'HallPing', 'RequestServerTime', 'ngpush_RegisterService')
REQUESTS = {rpc_index(name): name for name in REQUEST_NAMES}


def capture_value(value):
    if isinstance(value, bytes):
        return {'bytes_hex': value.hex()}
    if isinstance(value, dict):
        return {str(k): capture_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [capture_value(v) for v in value]
    return value


class HallExperiment(LoginSuccessExperiment):
    def __init__(self, out, emit, save, send, send_pair, passive=False):
        super().__init__(out, emit, save, send, send_pair)
        self.passive = passive
        self.requests = []

    def make_profile(self):
        profile = super().make_profile()
        # LOAD_PLAYER lets the original hall entry step initialize its FSM branches.
        profile['login_type'] = 2
        return profile

    def poll(self, account_state):
        if self.flow.state == 'PLAYER_PROMOTION_SENT':
            return False
        return super().poll(account_state)

    def request(self, frame):
        if self.flow.state == 'WAIT_LOGIN':
            return super().request(frame)
        if self.flow.state != 'PLAYER_PROMOTION_SENT':
            raise ValueError('hall traffic before the ordered player bootstrap')
        fields = decode(frame.payload, 'EntityMessage') if frame.method_index == 3 else {}
        index = fields.get('method', {}).get('index')
        name = REQUESTS.get(index)
        raw = fields.get('parameters', b'')
        parameters = msgpack.unpackb(raw, raw=True, strict_map_key=False) if raw else {}
        if isinstance(parameters, dict):
            parameters = {k.decode('ascii') if isinstance(k, bytes) and k.isascii() else k: v
                          for k, v in parameters.items()}
        record = self.emit('hall_request', order=len(self.requests) + 1,
            gate_index=frame.method_index, entity_id_hex=fields.get('id', b'').hex(),
            entity_method_index=index, method_name=name, parameters=capture_value(parameters),
            parameters_hex=raw.hex(),
            response_enabled=not self.passive, frame_hex=frame.encode().hex())
        self.requests.append(record)
        self.save('hall_requests.json', self.requests)
        if self.passive or fields.get('id') != self.player_entity_id or name not in ('GetHallActs', 'HallPing', 'RequestServerTime'):
            return False
        if type(parameters) is not dict:
            raise ValueError('hall parameters must be a map')
        if name in ('GetHallActs', 'RequestServerTime'):
            if parameters:
                raise ValueError(name + ' requires the source-backed empty request')
            response = (empty_hall_activities() if name == 'GetHallActs' else
                        player_callback('UpdateServerTime', {'t': time.time_ns() // 1000000}))
        else:
            if set(parameters) != {'time'} or type(parameters['time']) is not int:
                raise ValueError('HallPing requires the original integer time')
            response = player_callback('HallPong', {'time': parameters['time']})
        self.transmit('hall_response', response, request_order=record['order'],
                      request_name=name, entity_id_hex=self.player_entity_id.hex())
        return False
