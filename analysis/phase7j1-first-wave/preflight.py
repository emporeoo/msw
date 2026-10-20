"""7J-1 history verification without older phases' obsolete HEAD locks."""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
module = load
J0 = ROOT / 'analysis/phase7j0-native-movement'
prior = load('j1_prior_preflight', J0 / 'preflight.py')
EQ1, I2 = prior.EQ1, prior.I2
database, database_running = prior.database, prior.database_running
verify_i2 = prior.verify_i2
original_successors = prior.supersessions()
def supersessions():
    paths = sorted(PHASE.glob('implementation_pins_v*.json'), key=lambda p: int(p.stem.rsplit('v',1)[1]))
    rows = json.loads(paths[-1].read_text()).get('superseded', {}) if paths else {}
    for name, row in rows.items():
        if not name.startswith('server/') or '/tests/' in name or not row.get('reason'):
            raise ValueError('invalid scoped production successor: ' + name)
        if row['original_sha256'] != entry()['production'][name]:
            raise ValueError('successor entry mismatch: ' + name)
    return {name: row['resulting_sha256'] for name, row in rows.items()}
def entry():
    return json.loads((PHASE / 'implementation-entry.json').read_text())
def verify():
    current = entry()
    for manifest in ('source_hashes.json', 'soldier_source_hashes.json',
                     'projectile_source_hashes.json', 'packet_source_hashes.json'):
        sources = json.loads((PHASE / manifest).read_text())
        for row in sources.values() if isinstance(sources, dict) else sources:
            if sha(ROOT / row['path']) != row['sha256']:
                raise ValueError('source hash changed: ' + row['path'])
    successors = supersessions()
    prior.supersessions = lambda: {**original_successors, **successors}
    historical = json.loads((J0 / 'entry.json').read_text())
    for name, digest in historical['protected'].items():
        if sha(ROOT / name) != successors.get(name, original_successors.get(name, digest)):
            raise ValueError('protected historical path changed: ' + name)
    for name, digest in current['production'].items():
        if sha(ROOT / name) != successors.get(name, digest):
            raise ValueError('production changed without scoped successor: ' + name)
    for name, digest in current['j0_files'].items():
        if sha(ROOT / name) != digest:
            raise ValueError('7J-0 evidence changed: ' + name)
    frozen = json.loads((J0 / 'scope_freeze_final.json').read_text())
    for name, digest in frozen['files'].items():
        if sha(J0 / name) != digest:
            raise ValueError('frozen 7J-0 path changed: ' + name)
    pins = json.loads((J0 / 'implementation_pins_v9.json').read_text())
    for name, digest in pins['pins'].items():
        if name in current['entry_pin_doc_differences']:
            if digest != current['entry_pin_doc_differences'][name]['pinned_sha256']:
                raise ValueError('entry pin difference changed: ' + name)
            continue
        if sha(ROOT / name) != successors.get(name, digest):
            raise ValueError('7J-0 pin changed: ' + name)
    if prior.git('rev-parse', 'HEAD') != current['head'] or prior.git('diff', '--cached', '--name-only'):
        raise ValueError('HEAD/index changed')
    prior.verify_eq1()
    verify_i2()
    return {**current, 'protected': historical['protected']}
if __name__ == '__main__':
    result = verify()
    print(json.dumps(dict(head=result['head'], protected=len(result['protected']))))
