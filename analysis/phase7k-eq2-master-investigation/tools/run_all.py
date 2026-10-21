"""Regenerate every research table in order and record or check their hashes.

    .venv\\Scripts\\python.exe -I analysis/phase7k-eq2-master-investigation/tools/run_all.py --record
    .venv\\Scripts\\python.exe -I analysis/phase7k-eq2-master-investigation/tools/run_all.py --check

Prerequisite (once): ``select_overlays.py --decode`` and ``build_index.py`` populate the ignored
``private/`` directory. Only recovered text is read; nothing recovered is imported or executed.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PHASE = TOOLS.parent
STEPS = ('select_overlays.py', 'scan_scripts.py', 'roster.py', 'equipment.py', 'families.py',
         'notifies.py', 'notify_schema.py', 'export_tables.py', 'propose_batches.py', 'pin_sources.py')
OUTPUTS = ('active_overlay_selection.json', 'action_primitives.json', 'spell_scripts.json', 'hero_roster.json',
           'equipment_catalogue.json', 'hero_families.json', 'notify_inventory.json', 'notify_schema.json',
           'hero_kit_matrix.csv', 'equipment_matrix.csv', 'summary.json', 'proposed_batches.json')
RECORD = PHASE / 'data/outputs.sha256.json'


def digest():
    out = {name: hashlib.sha256((PHASE / 'data' / name).read_bytes()).hexdigest() for name in OUTPUTS}
    out.update({'tools/' + p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(TOOLS.glob('*.py'))})
    return out


def main():
    for step in STEPS:
        subprocess.run([sys.executable, '-I', str(TOOLS / step)], check=True, stdout=subprocess.DEVNULL)
    now = digest()
    if '--record' in sys.argv:
        RECORD.write_text(json.dumps(now, indent=1, sort_keys=True) + '\n', encoding='utf-8')
        print('recorded', len(now))
    else:
        old = json.loads(RECORD.read_text(encoding='utf-8'))
        bad = sorted(k for k in set(old) | set(now) if old.get(k) != now.get(k))
        print('PASS: %d outputs reproduce' % len(now) if not bad else 'FAIL: ' + ', '.join(bad))
        sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
