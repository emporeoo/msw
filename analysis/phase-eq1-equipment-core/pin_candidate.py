"""Create a new immutable version of EQ-1 implementation/verification pins."""
import json
from pathlib import Path
import sys

from preflight import PHASE, ROOT, sha, verify


def main():
    verify()
    version = int(sys.argv[1])
    target = PHASE / ('implementation_pins_v%d.json' % version)
    if target.exists():
        raise ValueError('pin version already exists')
    entry = json.loads((PHASE / 'entry.json').read_text())
    files = [ROOT / n for n, h in entry['tracked_hashes'].items()
             if n.startswith('server/') and (ROOT / n).is_file() and sha(ROOT / n) != h]
    files += [ROOT / 'server/combat_gateway/equipment.py', ROOT / 'server/combat_gateway/equipment_data.json']
    files += [p for p in PHASE.rglob('*') if p.is_file() and p.suffix in ('.py', '.json')
              and 'private' not in p.parts and '__pycache__' not in p.parts
              and not p.name.startswith(('implementation_pins_', 'tests-', 'publication-audit'))]
    pins = {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(set(files))}
    target.write_text(json.dumps(dict(phase='EQ-1', version=version, pins=pins), indent=2) + '\n')
    print('Pinned', len(pins), 'candidate files; version', version)


if __name__ == '__main__':
    main()
