"""Empty hall activities supported by the active activity component."""
import hashlib

import msgpack

from .framing import Frame
from .player import PLAYER_ENTITY_ID
from .protocol import bytes_field, encode_varint


def rpc_index(name):
    return int.from_bytes(hashlib.md5((name + '0').encode()).digest()[-4:], 'big') & 0x7fffffff


def player_callback(name, parameters):
    identifier = b'\x10' + encode_varint(rpc_index(name) << 1)
    return Frame(5, bytes_field(2, PLAYER_ENTITY_ID) + bytes_field(3, identifier) +
                 bytes_field(4, msgpack.packb(parameters, use_bin_type=False)))


def empty_hall_activities():
    # The untyped CLIENT_STUB requires the positional argument envelope.
    return player_callback('GetHallActivityCb', {'_': [[]]})
