"""Find source-named mapper assets in retained archives and decode supported formats."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tools'))
from msw_validation_sample import murmur3
from msw_script_decoder import undo_expk


if __name__ == '__main__':
    names = ['maps/5v5_marvel' + layer + '.map' for layer in ('', '_wall', '_wuzhudang', '_inquanshui')]
    candidates = {}
    for name in names:
        for variant in (name, name.replace('/', '\\'), name.split('/')[-1]):
            candidates[murmur3(variant.encode())] = (name, variant)
    paths = [OUT / 'private/Documents/res.npk', ROOT / 'extracted-obb/res.npk',
             ROOT / 'extracted-obb/res/scene.npk', ROOT / 'extracted-obb/res/scene_low.npk']
    rows = []
    for path in paths:
        if not path.exists():
            continue
        with path.open('rb') as stream:
            header = struct.unpack('<6I', stream.read(24))
            stream.seek(header[5])
            table = stream.read(header[1] * 28)
            for off in range(0, len(table), 28):
                entry = struct.unpack_from('<7I', table, off)
                ident, offset, size, rawsize, _, crc, flags = entry
                if ident not in candidates:
                    continue
                name, variant = candidates[ident]
                stream.seek(offset)
                payload = bytearray(stream.read(size))
                row = dict(archive=path.relative_to(ROOT).as_posix(), name=name, hash_input=variant,
                           entry=list(entry), packed_sha256=hashlib.sha256(payload).hexdigest())
                if header[0] == 0x4b505845:
                    payload = bytearray(undo_expk(payload))
                enc, comp = flags >> 16 & 255, flags & 255
                try:
                    if enc == 4:
                        start = 0 if size < 129 else (rawsize >> 1) % (size - 128)
                        length = size if size < 129 else ((crc << 1) & 0xffffffff) % 96 + 32
                        key = (rawsize ^ crc) & 255
                        for i in range(start, min(start + length, size)):
                            payload[i] ^= key
                            key = (key + 1) & 255
                    elif enc:
                        raise ValueError('unsupported encryption ' + str(enc))
                    if comp == 1:
                        payload = zlib.decompress(payload)
                    elif comp:
                        raise ValueError('unsupported compression ' + str(comp))
                    assert len(payload) == rawsize
                    assert murmur3(payload) == crc
                    dest = OUT / 'private/maps' / (path.stem + '-' + name.split('/')[-1])
                    dest.parent.mkdir(exist_ok=True)
                    dest.write_bytes(payload)
                    row.update(raw_sha256=hashlib.sha256(payload).hexdigest(), magic=bytes(payload[:4]).hex(),
                               output=dest.relative_to(ROOT).as_posix())
                except (ValueError, AssertionError) as error:
                    row['error'] = str(error)
                rows.append(row)
    (OUT / 'map_assets.json').write_text(json.dumps(rows, indent=2) + '\n')
    print(json.dumps(rows, indent=2))
