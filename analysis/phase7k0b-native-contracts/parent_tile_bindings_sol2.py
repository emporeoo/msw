"""Read exact ARM64 parent-tile bindings and mapper slots; no native execution."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'analysis/phase7j0-native-movement/native_bindings.py'
TARGET = HERE / 'parent_tile_bindings_sol2.json'


def derive():
    spec = importlib.util.spec_from_file_location('parent_tile_binding_base', BASE)
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    data = (ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so').read_bytes()
    assert hashlib.sha256(data).hexdigest() == base.EXPECTED
    segments, dynamic = base.elf.parse(data)
    relative = {offset: value for offset, kind, _, value in base.elf.relas(data, segments, dynamic) if kind == 1027}
    def text(address):
        offset = base.elf.v2o(segments, address)
        return data[offset:data.index(b'\0', offset)].decode('ascii')
    names = {'GetParentTileId', 'SetParentTile'}
    methods = {}
    for slot in range(*base.MAPPER_TABLE, 32):
        if slot not in relative:
            break
        name = text(relative[slot])
        if name in names:
            methods[name] = hex(relative[slot + 8])
    assert set(methods) == names
    return dict(classification='CONFIRMED ARM64 static bindings; runtime behavior UNKNOWN',
                native_sha256=base.EXPECTED, methods=methods,
                mapper_vtable=hex(base.MAPPER_VTABLE),
                slots={hex(slot): hex(relative[base.MAPPER_VTABLE + slot]) for slot in (0x4b0, 0x4d8, 0x618)},
                formats={hex(address): text(address) for address in (0x1e873e4, 0x1dc80ec)},
                base_tool_sha256=hashlib.sha256(BASE.read_bytes()).hexdigest(),
                boundary='Static research only; no GX/GB/GM acceptance, live consumer or device result')


if __name__ == '__main__':
    data = (json.dumps(derive(), indent=2, sort_keys=True) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == data
    else:
        with TARGET.open('xb') as stream:
            stream.write(data)
    print(data.decode())
