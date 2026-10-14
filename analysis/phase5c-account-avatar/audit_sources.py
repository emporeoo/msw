"""Select installed scripts as inert archive bytes; never import game modules."""
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
STEMS = ['2a773c5f', '70d9efcf', '4e3a1e41', 'f6cb771d', 'c62300e0',
         '5cffb367', 'e6eb25df', '17c141ab', '71e7c907', 'ee64c665',
         '45d4c765', '7bee0c97', '43dc30b2', 'ac040fa9', '22db36fd',
         '1f09877d', '3ccb765a', '6662fb62', '81920577', '8559c053',
         '947ac97c', '99de68cd', 'a38a9cc7', 'abbb4c0c', 'c88718b4',
         'd25f6b0e', 'e24e9435', 'e9467b5b']


def main():
    stems = sys.argv[1:] or STEMS
    manifest = json.loads((ROOT / 'recovered-client/original_manifest.json').read_text())['inputs']
    archives = []
    for path in (OUT / 'private/Documents/script.npk', ROOT / 'extracted-obb/script.npk'):
        data = path.read_bytes()
        header = struct.unpack_from('<6I', data)
        entries = {e[0]: e for e in (struct.unpack_from('<7I', data, header[5] + i * 28)
                                    for i in range(header[1]))}
        archives.append((path, data, entries, header))
    rows, paths = [], []
    dest = OUT / 'private/active-blobs'
    dest.mkdir(exist_ok=True)
    for stem in stems:
        old = manifest[stem + '.bin']
        for path, data, entries, header in archives:
            entry = entries.get(int(stem, 16))
            if entry is None:
                continue
            _, offset, size, rawsize, packed_crc, raw_crc, flags = entry
            assert flags == 0, (stem, flags)
            assert header[0] == 0x4b505845, header
            payload = data[offset:offset + size]
            target = dest / (stem + '.bin')
            target.write_bytes(payload)
            paths.append(str(target))
            rows.append({'stem': stem, 'virtual_filename': old['virtual_filename'],
                         'archive': str(path.relative_to(ROOT)), 'archive_sha256': hashlib.sha256(data).hexdigest(),
                         'entry': list(entry), 'sha256': hashlib.sha256(payload).hexdigest(),
                         'identical_original_blob': hashlib.sha256(payload).hexdigest() == old['source_sha256']})
            break
        else:
            raise ValueError('missing active entry: ' + stem)
    (OUT / 'source_selection.json').write_text(json.dumps(rows, indent=2) + '\n')
    (OUT / 'private/manifest.json').write_text(json.dumps(paths))
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
