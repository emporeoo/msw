"""Source-backed PlayerAvatar bootstrap for the login boundary experiment."""
import hashlib

import msgpack

from .bootstrap import validate_entity_id
from .framing import Frame
from .protocol import bytes_field, encode_varint, serialize_entity_info
from .promotion import BECOME_PLAYER_INDEX

PLAYER_ENTITY_ID = b'MSWLOGIN0001'
PLAYER_CLASS_INDEX = int.from_bytes(hashlib.md5(b'PlayerAvatar0').digest()[-4:], 'big') & 0x7fffffff


def player_profile(server_time_ms, region):
    if type(server_time_ms) is not int or server_time_ms <= 0 or region != 4:
        raise ValueError('expected server epoch milliseconds and audited MAS region')
    return {'svr_time': server_time_ms,
            'base_comp': {'account': 'msw-development', 'aid': 1, 'role_guid': 1,
                          'login_entry': 950104, 'hall_stub': 0, 'region': region},
            'hero_comp': {}, 'combat_comp': {}, 'rank_comp': {}, 'display_comp': {}}


def player_create_frame(profile, entity_id=PLAYER_ENTITY_ID):
    validate_entity_id(entity_id)
    payload = msgpack.packb(profile, use_bin_type=False)
    return Frame(3, serialize_entity_info(PLAYER_CLASS_INDEX, entity_id, payload))


def player_promote_frame(entity_id=PLAYER_ENTITY_ID):
    identifier = b'\x10' + encode_varint(BECOME_PLAYER_INDEX << 1)
    return Frame(5, bytes_field(2, entity_id) + bytes_field(3, identifier))


def callback_target(frame, entity_id):
    prefix = bytes_field(2, PLAYER_ENTITY_ID)
    if frame.method_index == 5 and frame.payload.startswith(prefix):
        return Frame(5, bytes_field(2, entity_id) + frame.payload[len(prefix):])
    return frame
