"""Opt-in login progression; no lobby responses or SDK authentication."""
import json
import time

from .login import parse_login_request
from .player import PLAYER_CLASS_INDEX, PLAYER_ENTITY_ID, player_create_frame, player_profile, player_promote_frame
from .protocol import decode
from .state import LoginState
from .player import callback_target


class LoginExperiment:
    player_entity_id = PLAYER_ENTITY_ID
    def __init__(self, out, emit, save, send):
        self.out, self.emit, self.save, self.send = out, emit, save, send
        self.flow = LoginState()
        self.sent_bytes = 0
        self.sent_count = 0
        self.boundary_captured = False

    def request(self, frame):
        if self.flow.state == 'WAIT_LOGIN':
            request = parse_login_request(frame)
            self.flow.received(request)
            self.flow.pending_player_id = self.player_entity_id
            self.save('actual_login.json', request)
            self.emit('login_received', region=request['region'], sdk_uid_supplied=bool(request['auth'].get('u')),
                      sdk_token_supplied=bool(request['auth'].get('t')), state=self.flow.state)
            return False
        if self.boundary_captured:
            return True
        self.boundary_captured = True
        fields = decode(frame.payload, 'EntityMessage') if frame.method_index == 3 else {}
        hall_request = (fields.get('id') == self.player_entity_id and
                        fields.get('method') == {'index': 1110560292} and
                        fields.get('parameters') == b'\x80')
        before = self.flow.state
        self.flow.state = 'LOBBY_REQUEST_CAPTURED' if hall_request else 'UNCLASSIFIED_BOUNDARY'
        self.save('first_post_login_rpc.json', {'method_index': frame.method_index,
            'frame_hex': frame.encode().hex(), 'state_before': before, 'state': self.flow.state,
            'entity_method_name': 'GetHallActs' if hall_request else None})
        self.emit('post_login_boundary', state=self.flow.state,
                  entity_method_name='GetHallActs' if hall_request else None)
        return True

    def transmit(self, name, frame, **values):
        frame = callback_target(frame, self.player_entity_id)
        wire = self.send(frame)
        self.sent_bytes += len(wire)
        self.sent_count += 1
        record = self.emit(name, method_index=frame.method_index, plain_frame_hex=frame.encode().hex(),
                           protobuf_hex=frame.payload.hex(), hex=wire.hex(), length=len(wire), **values)
        self.save(name + '.json', record)

    def poll(self, account_state):
        if self.flow.state == 'LOGIN_RECEIVED' and account_state == 'ACCOUNT_PROMOTED':
            profile = player_profile(time.time_ns() // 1000000, self.flow.region)
            self.transmit('player_create_sent', player_create_frame(profile,self.player_entity_id), profile=profile,
                          entity_id_hex=self.player_entity_id.hex(), class_index=PLAYER_CLASS_INDEX)
            self.flow.advance('LOGIN_RECEIVED', 'PLAYER_CREATE_SENT')
        proof = self.out / 'player-created.json'
        if self.flow.state == 'PLAYER_CREATE_SENT' and proof.exists():
            value = json.loads(proof.read_text())
            expected = {'entity_id': self.player_entity_id.hex(), 'class_name': 'PlayerAvatar', 'received_seq': 3,
                        'proxy_owner_matches': True, 'proxy_stub_matches': True, 'player_present': False,
                        'aid': 1, 'region': 4, 'original_init_completed': True, 'original_create_completed': True}
            if any(value.get(k) != v for k, v in expected.items()):
                raise ValueError('PlayerAvatar runtime creation proof mismatch')
            self.flow.advance('PLAYER_CREATE_SENT', 'PLAYER_CREATED')
            self.transmit('player_promotion_sent', player_promote_frame(self.player_entity_id), entity_id_hex=self.player_entity_id.hex())
            self.flow.advance('PLAYER_CREATED', 'PLAYER_PROMOTION_SENT')
        boundary = self.out / 'lobby-boundary.json'
        if boundary.exists():
            value = json.loads(boundary.read_text())
            if self.flow.state != 'PLAYER_PROMOTION_SENT' or not value.get('player_present'):
                raise ValueError('lobby proof arrived out of order')
            self.flow.advance('PLAYER_PROMOTION_SENT', 'LOBBY_BOUNDARY')
            self.emit('lobby_boundary_proven', proof=value)
            return True
        return False
