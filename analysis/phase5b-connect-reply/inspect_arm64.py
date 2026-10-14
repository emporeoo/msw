"""Inspect the matched ELF as data and seed bounded native analysis."""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'analysis/protocol-login'))
from extract_descriptors import schema

EXPECTED = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'
data = (ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so').read_bytes()
assert hashlib.sha256(data).hexdigest() == EXPECTED
phoff, shoff = struct.unpack_from('<QQ', data, 32)
phsize, phnum, shsize, shnum, shstr = struct.unpack_from('<5H', data, 54)
segments = [struct.unpack_from('<II6Q', data, phoff + i * phsize) for i in range(phnum)]
sections = [struct.unpack_from('<II4QII2Q', data, shoff + i * shsize) for i in range(shnum)]
ns = sections[shstr]
names = data[ns[4]:ns[4] + ns[5]]

def va(offset):
    for kind, flags, off, addr, _, size, _, _ in segments:
        if kind == 1 and off <= offset < off + size:
            return addr + offset - off
    raise ValueError('not in PT_LOAD')

result = {'binary_sha256': EXPECTED, 'segments': segments, 'descriptors': [], 'symbols': []}
all_symbols = []
for filename in ('client_gate.proto', 'common.proto'):
    previous = (ROOT / 'analysis/protocol-login/native' / (filename + '.descriptor.bin')).read_bytes()
    offset = data.find(previous)
    if offset < 0:
        raise ValueError('descriptor differs: ' + filename)
    assert data.find(previous, offset + 1) < 0
    (OUT / 'native').mkdir(exist_ok=True)
    (OUT / 'native' / (filename + '.descriptor.bin')).write_bytes(previous)
    result['descriptors'].append({'file_offset': hex(offset), 'elf_va': hex(va(offset)), 'size': len(previous), 'sha256': hashlib.sha256(previous).hexdigest(), **schema(previous)})
for s in sections:
    if s[1] not in (2, 11):
        continue
    st = sections[s[6]]
    strings = data[st[4]:st[4] + st[5]]
    for off in range(s[4], s[4] + s[5], s[9]):
        name, info, other, idx, addr, size = struct.unpack_from('<IBBHQQ', data, off)
        name = strings[name:strings.find(b'\0', name)].decode('utf8', errors='replace')
        all_symbols.append((name, info & 15, addr, size))
        if any(term in name for term in ('connect_reply', 'send_connect_server', 'rpc_channel', 'rpc_request_parser', 'converter', 'IGateClient', 'ConnectServerReply', 'enable_compressor', 'enable_encrypter')):
            result['symbols'].append({'name': name, 'va': hex(addr), 'size': size})
(OUT / 'arm64_inventory.json').write_text(json.dumps(result, indent=2) + '\n')
private = OUT / 'private'
private.mkdir(exist_ok=True)
image = bytearray(max(s[3] + s[6] for s in segments if s[0] == 1))
for kind, flags, off, addr, _, size, _, _ in segments:
    if kind == 1:
        image[addr:addr + size] = data[off:off + size]
relocations = {}
for s in sections:
    if s[1] != 4:
        continue
    symtab = sections[s[6]]
    for off in range(s[4], s[4] + s[5], s[9]):
        addr, info, addend = struct.unpack_from('<QQq', data, off)
        typ, symbol = info & 0xffffffff, info >> 32
        value = None
        if typ == 1027:
            value = addend
        elif typ in (257, 1025, 1026):
            symaddr = struct.unpack_from('<Q', data, symtab[4] + symbol * symtab[9] + 8)[0]
            if symaddr:
                value = symaddr + addend
        if value is not None:
            struct.pack_into('<Q', image, addr, value)
            relocations[str(typ)] = relocations.get(str(typ), 0) + 1
(private / 'arm64-mapped.bin').write_bytes(image)
plt = next(s for s in sections if names[s[0]:names.find(b'\0', s[0])] == b'.plt')
rela = next(s for s in sections if names[s[0]:names.find(b'\0', s[0])] == b'.rela.plt')
symtab = sections[rela[6]]
st = sections[symtab[6]]
strings = data[st[4]:st[4] + st[5]]
for i, off in enumerate(range(rela[4], rela[4] + rela[5], rela[9])):
    _, info, _ = struct.unpack_from('<QQq', data, off)
    nameidx = struct.unpack_from('<I', data, symtab[4] + (info >> 32) * symtab[9])[0]
    name = strings[nameidx:strings.find(b'\0', nameidx)].decode('utf8')
    all_symbols.append(('plt_' + name, 2, plt[3] + 32 + i * 16, 16))
(private / 'symbols.tsv').write_text('\n'.join(f'{addr:x}\t{typ}\t{size}\t{name}' for name, typ, addr, size in all_symbols if addr and name) + '\n')
(OUT / 'native/mapping.json').write_text(json.dumps({'source_sha256': EXPECTED, 'derived_image_sha256': hashlib.sha256(image).hexdigest(), 'segments': segments, 'applied_relocations': relocations, 'unresolved_imports': 'left unchanged; no runtime execution'}, indent=2) + '\n')
print(json.dumps({'descriptors': [{k: d[k] for k in ('name','elf_va','file_offset','size','sha256')} for d in result['descriptors']], 'symbol_count': len(all_symbols), 'relocations': relocations}, indent=2))
