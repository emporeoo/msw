"""One indexed AccountAvatar promotion, gated by observed creation."""
from .bootstrap import ACCOUNT_ENTITY_ID, validate_entity_id
from .framing import Frame
from .protocol import bytes_field, decode, encode_varint

ENTITY_MESSAGE_INDEX = 5
BECOME_PLAYER_INDEX = 1487976255
TRY_LOGIN_GAME_INDEX = 1900374146


def become_player_frame():
    identifier = b'\x10' + encode_varint(BECOME_PLAYER_INDEX << 1)
    payload = bytes_field(2, ACCOUNT_ENTITY_ID) + bytes_field(3, identifier)
    frame = Frame(ENTITY_MESSAGE_INDEX, payload)
    validate_promotion(frame)
    return frame


def validate_promotion(frame):
    if frame.method_index != ENTITY_MESSAGE_INDEX:
        raise ValueError('promotion must use IGateClient.entity_message index 5')
    fields = decode(frame.payload, 'EntityMessage')
    if set(fields) != {'id', 'method'}:
        raise ValueError('promotion differs from the audited minimum field set')
    validate_entity_id(fields['id'])
    if fields['id'] != ACCOUNT_ENTITY_ID:
        raise ValueError('promotion must target the created AccountAvatar')
    if fields['method'] != {'index': BECOME_PLAYER_INDEX}:
        raise ValueError('promotion must use the salt-0 become_player index')
    return fields


class PromotionOrder:
    def __init__(self):
        self.state = 'WAIT_CONNECT'

    def advance(self, expected, target):
        if self.state != expected:
            raise ValueError(f'invalid gateway transition {self.state} -> {target}')
        self.state = target

    def connected(self):
        self.advance('WAIT_CONNECT', 'CONNECTED')

    def creation_sent(self):
        self.advance('CONNECTED', 'ACCOUNT_CREATE_SENT')

    def confirm_created(self, proof):
        expected = {'status': 5, 'con_type': 1, 'compressor': True, 'encrypted': False,
                    'received_seq': 1, 'entity_id': ACCOUNT_ENTITY_ID.hex(),
                    'class_name': 'AccountAvatar', 'proxy_owner_matches': True,
                    'proxy_stub_matches': True, 'account_present': False,
                    'player_present': False, 'become_player_index': BECOME_PLAYER_INDEX,
                    'recv_salt': '0'}
        if any(proof.get(k) != v for k, v in expected.items()):
            raise ValueError('runtime proof does not establish the created promotion target')
        self.advance('ACCOUNT_CREATE_SENT', 'ACCOUNT_CREATED')

    def promotion_sent(self):
        self.advance('ACCOUNT_CREATED', 'PROMOTION_SENT')

    def confirm_promoted(self, proof):
        expected = {'entity_id': ACCOUNT_ENTITY_ID.hex(), 'received_seq': 2,
                    'account_is_entity_at_login': True, 'original_callback_completed': True,
                    'login_routine_entered': True}
        if any(proof.get(k) != v for k, v in expected.items()):
            raise ValueError('runtime proof does not establish original account promotion')
        self.advance('PROMOTION_SENT', 'ACCOUNT_PROMOTED')
