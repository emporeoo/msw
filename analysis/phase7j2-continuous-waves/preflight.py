"""Verify historical contracts and scoped successors at the committed 7J-1 baseline."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))
J1 = ROOT / 'analysis/phase7j1-first-wave'
J0 = ROOT / 'analysis/phase7j0-native-movement'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prior = load('j2_prior_preflight', J1 / 'preflight.py')
EQ1, I2 = prior.EQ1, prior.I2
database, database_running = prior.database, prior.database_running
verify_i2 = prior.verify_i2
old_entry, old_successors = prior.entry(), prior.supersessions()


def entry():
    return json.loads((PHASE / 'implementation-entry.json').read_text())


def supersessions():
    paths = sorted(PHASE.glob('implementation_pins_v*.json'), key=lambda p: int(p.stem.rsplit('v', 1)[1]))
    pins = json.loads(paths[-1].read_text()) if paths else {}
    rows = pins.get('superseded', {})
    baseline = entry()['production']
    for name, row in rows.items():
        if (not name.startswith('server/') or '/tests/' in name or not row.get('reason')
                or row['original_sha256'] != baseline[name]):
            raise ValueError('invalid scoped successor: ' + name)
    docs = pins.get('operational_documentation', {})
    for name, row in docs.items():
        if name != 'server/combat_gateway/README.md' or not row.get('reason'):
            raise ValueError('unscoped operational document: ' + name)
        original = subprocess.check_output(['git', 'show', entry()['head'] + ':' + name], cwd=ROOT)
        if hashlib.sha256(original).hexdigest() != row['original_sha256']:
            raise ValueError('operational document baseline changed: ' + name)
        if sha(ROOT / name) != row['resulting_sha256']:
            raise ValueError('operational document changed after pin: ' + name)
    return {name: row['resulting_sha256'] for name, row in {**rows, **docs}.items()}


def verify():
    current = entry()
    successors = supersessions()
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    index = subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT, text=True).strip()
    if head != current['head'] or index:
        raise ValueError('HEAD/index changed')
    sources = json.loads((PHASE / 'source_hashes.json').read_text())
    for row in sources['recovered'].values():
        if sha(ROOT / row['path']) != row['sha256']:
            raise ValueError('recovered source hash changed: ' + row['path'])
    for name, digest in current['historical'].items():
        if sha(ROOT / name) != digest:
            raise ValueError('historical path changed: ' + name)
    for name, digest in current['production'].items():
        if sha(ROOT / name) != successors.get(name, digest):
            raise ValueError('production changed without successor: ' + name)
    # Reuse the historical content verifiers, replacing only their obsolete HEAD lock.
    prior.entry = lambda: {**old_entry, 'head': current['head']}
    prior.supersessions = lambda: {**old_successors, **successors}
    previous = prior.verify()
    return {**current, 'protected': previous['protected']}


if __name__ == '__main__':
    record = verify()
    print(json.dumps(dict(head=record['head'], historical=len(record['historical']),
                         protected=len(record['protected']))))
