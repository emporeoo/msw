"""Locate mapper binding tables in the exact ARM64 ELF without running game code."""
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
EXPECTED = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def inspect():
    path = ROOT / 'extracted-apk/lib/arm64-v8a/libclient.so'
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == EXPECTED
    assert data[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H', data, 18)[0] == 183
    old = ROOT / 'analysis/phase5b-connect-reply'
    mapping = json.loads((old / 'native/mapping.json').read_text())
    image = (old / 'private/arm64-mapped.bin').read_bytes()
    assert mapping['source_sha256'] == EXPECTED
    assert hashlib.sha256(image).hexdigest() == mapping['derived_image_sha256']
    private = OUT / 'private'
    private.mkdir(exist_ok=True)
    rows = []
    names = ('MoveOneStep', 'Update', 'SetParentTile', 'LoadMap', 'Init', 'InitUnitTrace',
             'AddTile', 'CreateTile', 'GetHeight', 'RayCast', 'PathFinding', 'mapper',
             'MoveTo', 'SetUnitSpeed', 'GetCurrentPositionInfo')
    for name in names:
        needle = name.encode() + b'\0'
        start = 0
        while (off := data.find(needle, start)) >= 0:
            start = off + 1
            if off and data[off - 1] not in (0, 10):
                continue
            va = next((addr + off - file_off for kind, _, file_off, addr, _, size, _, _
                       in mapping['segments'] if kind == 1 and file_off <= off < file_off + size), None)
            if va is None:
                continue
            refs = []
            ptr = struct.pack('<Q', va)
            pos = 0
            while (pos := image.find(ptr, pos)) >= 0:
                if pos % 8 == 0:
                    refs.append(dict(address=hex(pos), words=[hex(v) for v in
                                struct.unpack_from('<4Q', image, pos)]))
                pos += 1
            rows.append(dict(name=name, file_offset=hex(off), elf_va=hex(va), pointers=refs))
    (private / 'mapper-bindings.json').write_text(json.dumps(rows, indent=2) + '\n')
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    inspect()
