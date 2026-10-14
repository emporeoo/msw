"""Reproduce matched descriptor and bytecode checks without running game code."""
import ast
import hashlib
import json
from pathlib import Path
import sys
from xdis import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'analysis/protocol-login'))
sys.path.insert(0, str(ROOT / 'tools'))
from extract_descriptors import schema
from msw_marshal27 import Marshal27


def save(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2) + '\n')


def walk(code):
    yield code
    for value in code.co_consts:
        if hasattr(value, 'co_code'):
            yield from walk(value)


def main():
    binary = (ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so').read_bytes()
    expected = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
    assert hashlib.sha256(binary).hexdigest() == expected
    descriptors = []
    for name, offset, length in [('client_gate.proto', 0x1f8ae38, 1631), ('common.proto', 0x1f8baa8, 2168)]:
        data = binary[offset:offset + length]
        assert data == (ROOT / 'analysis/phase5b-connect-reply/native' / (name + '.descriptor.bin')).read_bytes()
        (OUT / 'native' / (name + '.descriptor.bin')).write_bytes(data)
        descriptors.append({'offset': hex(offset), 'sha256': hashlib.sha256(data).hexdigest(), **schema(data)})
    messages = {m['name']: m for d in descriptors for m in d['messages']}
    method = next(s for s in descriptors[0]['services'] if s['name'] == 'IGateClient')['methods'][3]
    assert method['name'] == 'create_entity' and method['input'] == '.mobile.server.EntityInfo'
    source = OUT / 'private/active-source/43dc30b2/common_pb2.py'
    tree = ast.parse(source.read_text())
    call = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'FileDescriptor')
    literal = next(k.value for k in call.keywords if k.arg == 'serialized_pb')
    data = ast.literal_eval(literal.args[0])
    if isinstance(data, str):
        data = data.encode('latin1')
    py_messages = {m['name']: m for m in schema(data)['messages']}
    chosen = {name: messages[name] for name in ('EntityInfo', 'Md5OrIndex', 'EntityMessage')}
    assert all(py_messages[name] == m for name, m in chosen.items())
    save('create_entity_schema.json', {'binary_sha256': expected, 'syntax': 'proto2', 'method': method,
         'service': 'IGateClient', 'descriptors': [{k: d[k] for k in ('name', 'offset', 'sha256')} for d in descriptors],
         'messages': chosen, 'equal_active_python_messages': True, 'protobuf_required_fields': [],
         'application_requirements': ['type resolving to AccountAvatar', 'valid unique ObjectId id', 'info decoding to an empty map'],
         'wire_types': {'EntityInfo': {'routes': 2, 'type': 2, 'id': 2, 'info': 2}, 'Md5OrIndex': {'md5': 2, 'index': 0}},
         'class_index': 1222445948, 'class_salt': '0', 'index_encoding': 'sint32 ZigZag varint, not int32',
         'native_evidence': 'native/create-entity.txt'})
    server_schema = ROOT / 'server/dev_gateway/schema.json'
    current = json.loads(server_schema.read_text())
    current['messages'].update({name: messages[name] for name in ('EntityInfo', 'Md5OrIndex')})
    server_schema.write_text(json.dumps(current, indent=2) + '\n')
    checks = []
    for stem, name in [('70d9efcf', 'init_from_dict'), ('70d9efcf', '__init__'), ('4e3a1e41', 'on_entity_creation')]:
        path = OUT / 'private/active-source' / stem / 'normalized.pyc'
        code = load_module(str(path))[3]
        target = next(c for c in walk(code) if c.co_name == name)
        instructions = [{'offset': i.offset, 'opname': i.opname, 'argrepr': i.argrepr} for i in Bytecode(target, opcode_27)]
        if name == 'init_from_dict':
            assert [i['opname'] for i in instructions] == ['LOAD_CONST', 'RETURN_VALUE']
            assert target.co_consts[0] is None
            reader = Marshal27((path.parent / 'decrypted.marshal').read_bytes())
            reader.load()
            raw = next(c for c in reader.codes if c.co_name == b'init_from_dict')
            assert raw.co_code.hex() == '8f000006'
        checks.append({'stem': stem, 'name': name, 'pyc_sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'instructions': instructions})
        if name == 'init_from_dict':
            checks[-1]['native_opcode_hex'] = raw.co_code.hex()
    save('bytecode_audit.json', checks)
    selection = json.loads((OUT / 'source_selection.json').read_text())
    for item in selection:
        folder = OUT / 'private/active-source' / item['stem']
        item['source_sha256'] = hashlib.sha256(next(folder.glob('*.py')).read_bytes()).hexdigest()
        item['pyc_sha256'] = hashlib.sha256((folder / 'normalized.pyc').read_bytes()).hexdigest()
    save('source_evidence.json', selection)
    print('Matched ARM64 descriptors, active Python messages, and AccountAvatar no-op bytecode verified.')


if __name__ == '__main__':
    main()
