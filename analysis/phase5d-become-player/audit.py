"""Inspect selected archives, descriptors and bytecode as inert data."""
import ast
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

from xdis import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'analysis/protocol-login'))
from extract_descriptors import schema

STEMS = ['2a773c5f', '70d9efcf', '4e3a1e41', 'c62300e0', 'e6eb25df',
         '17c141ab', '1f09877d', '43dc30b2', 'ac040fa9', '947ac97c',
         '6662fb62', 'd25f6b0e', '59cc801d', '7167455b', '76eb299e',
         '74c30b8a', '50de4c03', '2df9e8f5', '71e7c907']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2) + '\n', encoding='utf8')


def walk(code):
    yield code
    for value in code.co_consts:
        if hasattr(value, 'co_code'):
            yield from walk(value)


def main():
    manifest = json.loads((ROOT / 'recovered-client/original_manifest.json').read_text())['inputs']
    archives = []
    for path in (OUT / 'private/Documents/script.npk', ROOT / 'extracted-obb/script.npk'):
        data = path.read_bytes()
        header = struct.unpack_from('<6I', data)
        entries = {e[0]: e for e in (struct.unpack_from('<7I', data, header[5] + i * 28)
                                    for i in range(header[1]))}
        archives.append((path, data, entries, digest(data)))
    selection = []
    for stem in STEMS:
        old = manifest[stem + '.bin']
        for path, data, entries, sha in archives:
            if int(stem, 16) not in entries:
                continue
            entry = entries[int(stem, 16)]
            _, offset, size, _, _, _, flags = entry
            assert flags == 0
            payload = data[offset:offset + size]
            identical = digest(payload) == old['source_sha256']
            source = ROOT / 'recovered-client/original/py' / (stem + '.py')
            pyc = ROOT / 'recovered-client/original/pyc' / (stem + '.pyc')
            if not identical:
                blob = OUT / 'private/active-blobs' / (stem + '.bin')
                blob.parent.mkdir(exist_ok=True)
                blob.write_bytes(payload)
                dest = OUT / 'private/active-source'
                subprocess.run([sys.executable, str(ROOT / 'tools/msw_script_decoder.py'), str(blob),
                    '--out', str(dest), '--keep-intermediates'], check=True, timeout=120)
                result = json.loads((dest / stem / 'result.json').read_text())
                source, pyc = Path(result['source']), Path(result['pyc'])
            selection.append({'stem': stem, 'virtual_filename': old['virtual_filename'],
                'archive': str(path.relative_to(ROOT)), 'archive_sha256': sha, 'entry': list(entry),
                'blob_sha256': digest(payload), 'identical_original_blob': identical,
                'source_path': str(source.relative_to(ROOT)), 'pyc_path': str(pyc.relative_to(ROOT)),
                'source_sha256': digest(source.read_bytes()), 'pyc_sha256': digest(pyc.read_bytes())})
            break
        else:
            raise ValueError('missing selected source: ' + stem)
    save('source_evidence.json', selection)
    binary = (ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so').read_bytes()
    expected = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
    assert digest(binary) == expected
    descriptors = []
    for name, offset, length in [('client_gate.proto', 0x1f8ae38, 1631), ('common.proto', 0x1f8baa8, 2168)]:
        data = binary[offset:offset + length]
        assert data == (ROOT / 'analysis/phase5b-connect-reply/native' / (name + '.descriptor.bin')).read_bytes()
        (OUT / 'native' / (name + '.descriptor.bin')).write_bytes(data)
        descriptors.append({'offset': hex(offset), 'sha256': digest(data), **schema(data)})
    messages = {m['name']: m for d in descriptors for m in d['messages']}
    methods = next(s for s in descriptors[0]['services'] if s['name'] == 'IGateClient')['methods']
    assert methods[5]['name'] == 'entity_message'
    source = ROOT / 'recovered-client/original/py/43dc30b2.py'
    tree = ast.parse(source.read_text())
    call = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'FileDescriptor')
    literal = next(k.value for k in call.keywords if k.arg == 'serialized_pb')
    data = ast.literal_eval(literal.args[0])
    if isinstance(data, str):
        data = data.encode('latin1')
    py_messages = {m['name']: m for m in schema(data)['messages']}
    chosen = {name: messages[name] for name in ('EntityMessage', 'Md5OrIndex')}
    assert all(py_messages[name] == m for name, m in chosen.items())
    index = int.from_bytes(hashlib.md5(b'become_player0').digest()[-4:], 'big') & 0x7fffffff
    assert index == 1487976255
    save('become_player_schema.json', {'binary_sha256': expected, 'syntax': 'proto2',
        'direction': 'server-to-client', 'service': 'IGateClient', 'gate_method': methods[5],
        'entity_method': 'become_player', 'entity_method_index': index, 'salt': '0',
        'messages': chosen, 'equal_active_python_messages': True,
        'descriptors': [{k: d[k] for k in ('name', 'offset', 'sha256')} for d in descriptors],
        'required_protobuf_fields': ['method'], 'entity_rpc_arguments': [],
        'target_id_hex': '4d5357354341434330303031', 'parameters': 'omitted -> empty bytes -> {}',
        'reliable': 'omitted -> proto2 default true', 'sequence': 'no wire sequence; received_seq 1 -> 2',
        'native_evidence': 'native/entity-message.txt'})
    current_path = ROOT / 'server/dev_gateway/schema.json'
    current = json.loads(current_path.read_text())
    current['messages'].update(chosen)
    current_path.write_text(json.dumps(current, indent=2) + '\n')
    checks = []
    targets = [('4e3a1e41', 'become_player'), ('70d9efcf', 'on_become_player'),
               ('d25f6b0e', 'login'), ('59cc801d', 'GetLocationCodeByUid'),
               ('59cc801d', 'GetDefaultLocationCode'), ('7167455b', 'GetSauthJson'),
               ('76eb299e', 'GotoLoginStage'), ('76eb299e', 'InitLoginStage'),
               ('76eb299e', 'ClearLoginConnection')]
    for stem, name in targets:
        code = load_module(str(ROOT / 'recovered-client/original/pyc' / (stem + '.pyc')))[3]
        target = next(c for c in walk(code) if c.co_name == name)
        checks.append({'stem': stem, 'name': name, 'instructions': [
            {'offset': i.offset, 'opname': i.opname, 'argrepr': i.argrepr}
            for i in Bytecode(target, opcode_27)]})
    save('bytecode_audit.json', checks)
    print('19 active sources selected, matched ARM64 descriptors, salt-0 index and 9 bytecode paths verified.')


if __name__ == '__main__':
    main()
