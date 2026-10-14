"""Decode the source-backed TryLoginGame entity call without authenticating SDK data."""
import msgpack

from .bootstrap import ACCOUNT_ENTITY_ID
from .protocol import decode
from .promotion import TRY_LOGIN_GAME_INDEX

LOGIN_KEYS = {'auth', 'entry', 'pid', 'is_new', 'sauth', 'debug_key', 'is_audit',
              'region', 'hotfix_version', 'intranet_login'}


def text_values(value):
    if isinstance(value, bytes):
        return value.decode('utf8')
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            key = text_values(key)
            if key in result:
                raise ValueError('duplicate key after Python 2 string normalization')
            result[key] = text_values(item)
        return result
    if isinstance(value, list):
        return [text_values(item) for item in value]
    return value


def parse_login_request(frame):
    if frame.method_index != 3:
        raise ValueError('login must use IGateService.entity_message index 3')
    fields = decode(frame.payload, 'EntityMessage')
    if fields.get('id') != ACCOUNT_ENTITY_ID or fields['method'] != {'index': TRY_LOGIN_GAME_INDEX}:
        raise ValueError('login method or AccountAvatar target mismatch')
    if not fields.get('reliable', True):
        raise ValueError('login must be reliable')
    try:
        parameters = text_values(msgpack.unpackb(fields.get('parameters', b''), raw=False, strict_map_key=True))
    except (ValueError, TypeError, msgpack.UnpackException) as error:
        raise ValueError('invalid login MessagePack') from error
    if type(parameters) is not dict or set(parameters) != LOGIN_KEYS:
        raise ValueError('login differs from the source-backed ten-field map')
    expected = {'auth': dict, 'entry': int, 'pid': str, 'is_new': bool, 'sauth': str,
                'debug_key': str, 'is_audit': bool, 'region': int, 'hotfix_version': int,
                'intranet_login': bool}
    if any(type(parameters[k]) is not kind for k, kind in expected.items()):
        raise ValueError('login argument type mismatch')
    if not parameters['region']:
        raise ValueError('oversea login requires a selected region')
    return parameters
