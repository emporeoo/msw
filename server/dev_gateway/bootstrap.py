"""One AccountAvatar creation, without promotion or a fabricated profile."""
from .entity_payload import decode_account_init, encode_account_init
from .framing import Frame
from .protocol import decode, serialize_entity_info

CREATE_ENTITY_INDEX = 3
ACCOUNT_CLASS = 'AccountAvatar'
ACCOUNT_CLASS_INDEX = 1222445948
ACCOUNT_ENTITY_ID = b'MSW5CACC0001'


def validate_entity_id(entity_id):
    if type(entity_id) is not bytes or len(entity_id) != 12:
        raise ValueError('entity id must be 12 raw ObjectId bytes')


def validate_account_create(payload):
    fields = decode(payload, 'EntityInfo')
    if set(fields) != {'type', 'id', 'info'}:
        raise ValueError('creation differs from the audited field set')
    if fields['type'] != {'index': ACCOUNT_CLASS_INDEX}:
        raise ValueError('class identifier differs from salt-0 AccountAvatar')
    validate_entity_id(fields['id'])
    decode_account_init(fields['info'])
    return fields


def account_create_frame():
    validate_entity_id(ACCOUNT_ENTITY_ID)
    payload = serialize_entity_info(ACCOUNT_CLASS_INDEX, ACCOUNT_ENTITY_ID, encode_account_init({}))
    validate_account_create(payload)
    return Frame(CREATE_ENTITY_INDEX, payload)
