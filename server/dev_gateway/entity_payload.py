"""The verified fresh AccountAvatar consumes no initialization keys."""


def encode_account_init(value):
    if type(value) is not dict or value:
        raise ValueError('only the audited empty AccountAvatar map is supported')
    return b'\x80'


def decode_account_init(payload):
    if payload != b'\x80':
        raise ValueError('expected exactly the audited MessagePack empty map')
    return {}
