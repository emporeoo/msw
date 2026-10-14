"""Extract only named configuration entries and protobuf descriptors as inert data."""
import hashlib
import json
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
from msw_validation_sample import murmur3
from msw_script_decoder import undo_expk
from extract_descriptors import schema

def digest(data):
    return hashlib.sha256(data).hexdigest()

binary = (ROOT / 'extracted-apk/lib/armeabi-v7a/libclient.so').read_bytes()
phoff = struct.unpack_from('<I', binary, 28)[0]
phsize, phnum = struct.unpack_from('<HH', binary, 42)
segments = [struct.unpack_from('<8I', binary, phoff + i * phsize) for i in range(phnum)]
def elf_offset(address):
    # Ghidra rebases this ELF by 0x10000.
    address -= 0x10000
    for kind, off, va, _, size, _, _, _ in segments:
        if kind == 1 and va <= address < va + size:
            return off + address - va
    raise ValueError('address outside file segments')

native = {'binary_sha256': digest(binary), 'ghidra_rebase': '0x10000', 'descriptors': []}
for name, address, size in [('client_gate.proto', 0x01e120e5, 0x65f), ('common.proto', 0x01f41cc8, 0x878)]:
    off = elf_offset(address)
    data = binary[off:off + size]
    decoded = schema(data)
    if decoded['name'] != name:
        raise ValueError('native descriptor mismatch')
    (OUT / ('native/' + name + '.descriptor.bin')).write_bytes(data)
    native['descriptors'].append({'ghidra_address': hex(address), 'file_offset': off, 'size': size, 'sha256': digest(data), **decoded})
(OUT / 'native_descriptors.json').write_text(json.dumps(native, indent=2) + '\n', encoding='utf-8')
for d in native['descriptors']:
    print(d['name'], d['ghidra_address'], d['size'])
    for s in d['services']:
        print(s)

names = ['conf/pub.conf', 'conf/local_test.conf', 'conf/server.list', 'conf/account_control.list', 'conf/login.key', 'conf/login.pub', 'conf/client.conf']
candidates = {}
for name in names:
    for version in [name, name.replace('/', '\\'), name.split('/')[-1]]:
        candidates[murmur3(version.encode())] = (name, version)
inventory = []
for relative in ['extracted-obb/script.npk', 'extracted-obb/res.npk', 'revival/script.npk']:
    path = ROOT / relative
    if not path.exists():
        continue
    data = path.read_bytes()
    header = struct.unpack_from('<6I', data)
    archive = {'path': str(path), 'sha256': digest(data), 'header': header, 'matches': []}
    for i in range(header[1]):
        entry = struct.unpack_from('<7I', data, header[5] + i * 28)
        fileid, offset, size, rawsize, packed_crc, raw_crc, flags = entry
        if fileid not in candidates:
            continue
        name, variant = candidates[fileid]
        payload = bytearray(data[offset:offset + size])
        encryption = (flags >> 16) & 255
        compression = flags & 255
        item = {'name': name, 'hash_input': variant, 'entry_id': f'{fileid:08x}', 'offset': offset, 'packed_size': size, 'raw_size': rawsize, 'flags': flags, 'packed_sha256': digest(payload)}
        config_dir = OUT / 'config'
        config_dir.mkdir(exist_ok=True)
        packed_path = config_dir / (path.stem + '_' + name.replace('/', '_') + '.packed.bin')
        packed_path.write_bytes(payload)
        item['packed_output'] = str(packed_path)
        if header[0] == 0x4b505845:
            payload = bytearray(undo_expk(payload))
            item['expk_decoded_sha256'] = digest(payload)
            decoded_path = config_dir / (path.stem + '_' + name.replace('/', '_') + '.expk.bin')
            decoded_path.write_bytes(payload)
            item['expk_decoded_output'] = str(decoded_path)
        try:
            if encryption == 4:
                start = 0 if size < 129 else (rawsize >> 1) % (size - 128)
                length = size if size < 129 else ((raw_crc << 1) & 0xffffffff) % 96 + 32
                key = (rawsize ^ raw_crc) & 255
                for idx in range(start, min(start + length, size)):
                    payload[idx] ^= key
                    key = (key + 1) & 255
            elif encryption != 0:
                raise ValueError(f'unsupported encryption {encryption}')
            if compression == 1:
                payload = zlib.decompress(payload)
            elif compression == 3:
                raise ValueError('Oodle compression: native FUN_00efc530 case 3 calls OodleLZ_Decompress; existing tools do not decode it')
            elif compression != 0:
                raise ValueError(f'unsupported compression {compression}')
            if len(payload) != rawsize:
                raise ValueError('raw length mismatch')
            item['raw_sha256'] = digest(payload)
            item['text'] = bytes(payload).decode('utf-8')
            destination = OUT / 'config' / (path.stem + '_' + name.replace('/', '_'))
            destination.parent.mkdir(exist_ok=True)
            destination.write_bytes(payload)
            item['output'] = str(destination)
        except Exception as exc:
            item['error'] = str(exc)
        archive['matches'].append(item)
        print(relative, item)
    inventory.append(archive)
(OUT / 'asset_evidence.json').write_text(json.dumps(inventory, indent=2) + '\n', encoding='utf-8')
