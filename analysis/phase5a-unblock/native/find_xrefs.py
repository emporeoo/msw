"""Inspect ARM64 instruction operands as data to seed bounded Ghidra analysis."""
from pathlib import Path
import json
import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

root = Path(__file__).resolve().parents[3]
data = (root / 'extracted-apk/lib/arm64-v8a/libclient.so').read_bytes()
shoff = struct.unpack_from('<Q', data, 40)[0]
shsize, count, string_index = struct.unpack_from('<3H', data, 58)
sections = [struct.unpack_from('<II4QII2Q', data, shoff + i * shsize) for i in range(count)]
strings = sections[string_index]
names = data[strings[4]:strings[4] + strings[5]]
text = next(s for s in sections if names[s[0]:].split(b'\0', 1)[0] == b'.text')
targets = {data.index(s): s.decode() for s in (b'ReplaceXML\0', b'DocConfig\0', b'redirect.nxs\0')}
decoder = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
registers = {}
found = []
for addr, size, mnemonic, operands in decoder.disasm_lite(data[text[4]:text[4] + text[5]], text[3]):
    args = operands.split(', ')
    if mnemonic in ('adrp', 'adr'):
        try:
            registers[args[0]] = int(args[1].lstrip('#'), 0)
            if registers[args[0]] in targets:
                found.append({'address': hex(addr), 'target': hex(registers[args[0]]), 'string': targets[registers[args[0]]]})
        except ValueError:
            pass
    elif mnemonic == 'add' and len(args) == 3 and args[1] in registers and args[2].startswith('#'):
        result = registers[args[1]] + int(args[2][1:], 0)
        if result in targets:
            found.append({'address': hex(addr), 'target': hex(result), 'string': targets[result]})
        registers[args[0]] = result
Path(__file__).with_name('string_xrefs.json').write_text(json.dumps(found, indent=2))
print(json.dumps(found, indent=2))
