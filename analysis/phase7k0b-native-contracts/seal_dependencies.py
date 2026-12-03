"""Freeze this research revision's direct source, map, tool and evidence graph."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))


if __name__ == '__main__':
    from server.combat_gateway.mapper import DATA
    files = set()
    for name in ['server/combat_gateway/collision.py', 'server/combat_gateway/mapper.py',
                 'server/combat_gateway/mapper_data.json',
                 'analysis/phase7c9-collision-replication/mapper_buildings.json',
                 'analysis/phase7k0-kit-contract/sight-export-geometry-core.json']:
        files.add(ROOT / name)
    for item in DATA['maps'] + DATA['masks']:
        files.add(ROOT / 'analysis/phase7c9-collision-replication/private/maps' / item['file'])
    for path in HERE.iterdir():
        if path.suffix in ('.py', '.java') or path.name.startswith(('build-', 'sight-export-', 'inputs_v1')):
            files.add(path)
    files.update((HERE / 'live').glob('device_integrity-*.json'))
    for session in ['session0', 'session1', 'session2']:
        private = HERE / 'private' / session
        files.update(private / name for name in ['documents-before.json', 'package-hashes-before.json',
                                                 'neox.xml', 'neox-restored.xml', 'observer.nxs'])
    records = sorted(HERE.glob('sight-export-*.json'))
    records.append(ROOT / 'analysis/phase7k0-kit-contract/sight-export-geometry-core.json')
    inputs = json.loads((HERE / 'inputs_v1.json').read_text())
    files.update(ROOT / name for name in inputs['files'])
    out = dict(files={path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                      for path in sorted(files)},
               export_records=[path.relative_to(ROOT).as_posix() for path in records],
               owner_approved=False)
    target = HERE / 'provenance_v1.json'
    with target.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(out, indent=2) + '\n')
    print('Pinned', len(files), 'dependencies and', len(records), 'ARM64 export records')
