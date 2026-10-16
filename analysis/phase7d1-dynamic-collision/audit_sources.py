"""Select active modules and inspect their bytes without executing game code."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def main():
    manifest = json.loads((ROOT / 'recovered-client/original_manifest.json').read_text())['inputs']
    archives = []
    for path in (OUT.parent / 'phase7c9-collision-replication/private/Documents/script.npk', ROOT / 'extracted-obb/script.npk'):
        data = path.read_bytes()
        header = struct.unpack_from('<6I', data)
        entries = {e[0]: e for e in (struct.unpack_from('<7I', data, header[5] + i * 28)
                                   for i in range(header[1]))}
        archives.append((path, data, entries, hashlib.sha256(data).hexdigest()))
    target = OUT / 'source_evidence.json'
    rows = json.loads(target.read_text()) if target.exists() else []
    for stem in sys.argv[1:]:
        old = manifest[stem + '.bin']
        for path, data, entries, archive_sha in archives:
            if int(stem, 16) not in entries:
                continue
            entry = entries[int(stem, 16)]
            _, offset, size, _, _, _, flags = entry
            assert flags == 0
            payload = data[offset:offset + size]
            sha = hashlib.sha256(payload).hexdigest()
            source = ROOT / 'recovered-client/original/py' / (stem + '.py')
            pyc = ROOT / 'recovered-client/original/pyc' / (stem + '.pyc')
            if sha != old['source_sha256']:
                dest = OUT / 'private/active-source'
                blob = OUT / 'private/active-blobs' / (stem + '.bin')
                blob.parent.mkdir(exist_ok=True)
                blob.write_bytes(payload)
                subprocess.run([sys.executable, str(ROOT / 'tools/msw_script_decoder.py'), str(blob),
                    '--out', str(dest), '--keep-intermediates'], check=True, timeout=120)
                result = json.loads((dest / stem / 'result.json').read_text())
                source, pyc = Path(result['source']), Path(result['pyc'])
            rows = [r for r in rows if r['stem'] != stem]
            rows.append(dict(stem=stem, virtual_filename=old['virtual_filename'],
                archive=str(path.relative_to(ROOT)), archive_sha256=archive_sha, entry=list(entry),
                blob_sha256=sha, identical_original_blob=sha == old['source_sha256'],
                source_path=str(source.relative_to(ROOT)), pyc_path=str(pyc.relative_to(ROOT)),
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
            print(stem, str(source.relative_to(ROOT)))
            break
        else:
            raise ValueError('missing active module ' + stem)
    target.write_text(json.dumps(rows, indent=2) + '\n')


if __name__ == '__main__':
    main()
