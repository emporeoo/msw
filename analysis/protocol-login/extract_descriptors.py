"""Decode descriptor literals as data. Never import recovered protobuf modules."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

def varint(data, pos):
    value = shift = 0
    while True:
        byte = data[pos]
        pos += 1
        value |= (byte & 127) << shift
        if byte < 128:
            return value, pos
        shift += 7
        if shift > 70:
            raise ValueError('invalid varint')

def fields(data):
    result = []
    pos = 0
    while pos < len(data):
        tag, pos = varint(data, pos)
        wire = tag & 7
        if wire == 0:
            value, pos = varint(data, pos)
        elif wire == 2:
            length, pos = varint(data, pos)
            value = data[pos:pos + length]
            if len(value) != length:
                raise ValueError('truncated field')
            pos += length
        elif wire in (1, 5):
            length = 8 if wire == 1 else 4
            value = data[pos:pos + length]
            pos += length
        else:
            raise ValueError('invalid wire type')
        result.append((tag >> 3, value))
    return result

def one(fs, number, default=None):
    return next((v for n, v in fs if n == number), default)

def string(value):
    return value.decode('utf-8') if isinstance(value, bytes) else value

def enum(data):
    fs = fields(data)
    return {'name': string(one(fs, 1)), 'values': {string(one(fields(v), 1)): one(fields(v), 2) for n, v in fs if n == 2}}

def message(data):
    fs = fields(data)
    output = {'name': string(one(fs, 1)), 'fields': [], 'enums': [enum(v) for n, v in fs if n == 4]}
    for n, v in fs:
        if n == 2:
            f = fields(v)
            output['fields'].append({k: string(one(f, num)) for k, num in [('name', 1), ('number', 3), ('label', 4), ('type', 5), ('type_name', 6), ('default', 7)]})
    return output

def schema(data):
    fs = fields(data)
    output = {'name': string(one(fs, 1)), 'package': string(one(fs, 2)), 'messages': [message(v) for n, v in fs if n == 4], 'services': []}
    for n, v in fs:
        if n == 6:
            service = fields(v)
            methods = []
            for fn, fv in service:
                if fn == 2:
                    method = fields(fv)
                    methods.append({'index': len(methods), 'name': string(one(method, 1)), 'input': string(one(method, 2)), 'output': string(one(method, 3))})
            output['services'].append({'name': string(one(service, 1)), 'methods': methods})
    return output

if __name__ == '__main__':
    output = {}
    for stem in ['43dc30b2', 'ac040fa9']:
        path = ROOT / 'recovered-client/original/py' / (stem + '.py')
        tree = ast.parse(path.read_text(encoding='utf-8'))
        call = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'FileDescriptor')
        value = next(k.value for k in call.keywords if k.arg == 'serialized_pb')
        data = ast.literal_eval(value.args[0])
        if isinstance(data, str):
            data = data.encode('latin1')
        output[stem] = {'source': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'descriptor_sha256': hashlib.sha256(data).hexdigest(), **schema(data)}
        (OUT / (stem + '.descriptor.bin')).write_bytes(data)
    (OUT / 'python_descriptors.json').write_text(json.dumps(output, indent=2) + '\n', encoding='utf-8')
    for value in output.values():
        print(json.dumps(value, indent=2))
