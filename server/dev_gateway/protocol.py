"""Matched-build protobuf for the bounded connect and entity experiment."""
import json
from pathlib import Path
import re

BINARY_SHA256 = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
METHOD_INDEX = 2
SCHEMA = json.loads(Path(__file__).with_name('schema.json').read_text())
if SCHEMA['binary_sha256'] != BINARY_SHA256:
    raise ValueError('schema build mismatch')


def read_varint(data, offset):
    value = 0
    for shift in range(0, 70, 7):
        if offset == len(data):
            raise ValueError('truncated varint')
        byte = data[offset]
        offset += 1
        if shift == 63 and byte > 1:
            raise ValueError('varint exceeds uint64')
        value |= (byte & 127) << shift
        if byte < 128:
            return value, offset
    raise ValueError('varint exceeds uint64')


def decode(payload, message_name):
    message = SCHEMA['messages'][message_name]
    fields = {f['number']: f for f in message['fields']}
    result = {}
    offset = 0
    while offset < len(payload):
        tag, offset = read_varint(payload, offset)
        number, wire = tag >> 3, tag & 7
        field = fields.get(number)
        if field is None:
            raise ValueError(f'unexpected field {number}; raw capture retained')
        if field['name'] in result:
            raise ValueError('duplicate field outside the observed request shape')
        if wire != {12: 2, 14: 0, 11: 2, 17: 0, 8: 0, 5: 0}[field['type']]:
            raise ValueError('field wire type mismatch')
        value, offset = read_varint(payload, offset)
        if wire == 2:
            end = offset + value
            if end > len(payload):
                raise ValueError('truncated bytes field')
            value, offset = payload[offset:end], end
        elif field['type'] == 14:
            enum = next(e for e in message['enums'] if field['type_name'].endswith('.' + e['name']))
            if value not in enum['values'].values():
                raise ValueError('unknown enum value')
        elif field['type'] == 17:
            if value > 0xffffffff:
                raise ValueError('sint32 exceeds uint32 ZigZag encoding')
            value = (value >> 1) ^ -(value & 1)
        elif field['type'] == 5:
            if value > 0xffffffff and value < 0xffffffff80000000:
                raise ValueError('int32 outside sign-extended encoding')
            value &= 0xffffffff
            if value >= 0x80000000:
                value -= 0x100000000
        elif field['type'] == 8:
            if value not in (0, 1):
                raise ValueError('bool outside the bounded message shape')
            value = bool(value)
        if field['type'] == 11:
            value = decode(value, field['type_name'].rsplit('.', 1)[1])
        result[field['name']] = value
    if any(f['label'] == 2 and f['name'] not in result for f in fields.values()):
        raise ValueError('missing required protobuf field')
    return result


def parse_connect_server(frame):
    if frame.method_index != METHOD_INDEX:
        raise ValueError('first RPC is not connect_server index 2')
    return decode(frame.payload, 'ConnectServerRequest')


def validate_fresh_request(request):
    if set(request) != {'type', 'deviceid', 'entityid', 'authmsg', 'dstn'}:
        raise ValueError('request differs from the Phase 5A field set')
    if request['type'] != 0 or any(request[f] for f in ('entityid', 'authmsg', 'dstn')):
        raise ValueError('request is not the observed fresh connection')
    if re.fullmatch(b'[0-9a-f]{24}', request['deviceid']) is None:
        raise ValueError('unexpected transport deviceid encoding')


def serialize_connect_reply():
    # The required enum must be present even though the schema defaults to BUSY.
    return b'\x10\x01'


def encode_varint(value):
    if not 0 <= value <= 0xffffffffffffffff:
        raise ValueError('value outside uint64')
    output = bytearray()
    while value >= 128:
        output.append((value & 127) | 128)
        value >>= 7
    output.append(value)
    return bytes(output)


def bytes_field(number, value):
    return encode_varint((number << 3) | 2) + encode_varint(len(value)) + value


def serialize_entity_info(class_index, entity_id, info):
    if not 0 <= class_index <= 0x7fffffff:
        raise ValueError('class index outside positive sint32')
    identifier = b'\x10' + encode_varint(class_index << 1)
    return bytes_field(2, identifier) + bytes_field(3, entity_id) + bytes_field(4, info)


def json_fields(fields):
    return {k: {'hex': v.hex()} if isinstance(v, bytes) else json_fields(v) if isinstance(v, dict) else v
            for k, v in fields.items()}
