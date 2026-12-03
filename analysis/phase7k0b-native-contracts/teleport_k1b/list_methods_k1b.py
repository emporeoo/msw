"""List ``mapper`` Python method bindings (name -> ARM64 wrapper address) from relocations.

Read-only, hash-gated to the installed image, reusing the 7J-0 ELF/relocation reader that
bindings_v6.py already uses. No execution, no Ghidra, no ARMv7 data.
Usage: list_methods_k1b.py [Name ...]   (no names: list all)
       list_methods_k1b.py --vtable 0x<slot> [...]   (mapper vtable slot -> implementation)
"""
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('k1b_bindings_base', ROOT / 'analysis/phase7j0-native-movement/native_bindings.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


def methods():
    import hashlib
    data = (ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so').read_bytes()
    assert hashlib.sha256(data).hexdigest() == base.EXPECTED
    segments, dynamic = base.elf.parse(data)
    relative = {o: a for o, k, _, a in base.elf.relas(data, segments, dynamic) if k == 1027}

    def cstr(address):
        offset = base.elf.v2o(segments, address)
        return data[offset:data.index(b'\0', offset)].decode('ascii')

    found = {}
    for slot in range(*base.MAPPER_TABLE, 32):
        if slot not in relative:
            break
        found[cstr(relative[slot])] = hex(relative[slot + 8])
    return found, {hex(slot): hex(relative[base.MAPPER_VTABLE + slot]) for slot in range(0, 0x800, 8)
                   if base.MAPPER_VTABLE + slot in relative}


if __name__ == '__main__':
    table, vtable = methods()
    if sys.argv[1:2] == ['--vtable']:
        for slot in sys.argv[2:]:
            print(slot, vtable.get(hex(int(slot, 16))))
    else:
        for name in sys.argv[1:] or sorted(table):
            print(name, table.get(name))
