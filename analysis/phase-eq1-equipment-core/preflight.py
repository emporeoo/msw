"""Read-only entry/integrity checks; never execute recovered gameplay modules."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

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


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode().strip()


def database():
    import psycopg
    from server.persistence.db import database_url
    result = {}
    with psycopg.connect(database_url()) as conn:
        for table in ('accounts', 'players', 'schema_migrations'):
            rows = conn.execute('SELECT to_jsonb(t)::text FROM ' + table
                                + ' t ORDER BY to_jsonb(t)::text').fetchall()
            result[table] = dict(count=len(rows), sha256=hashlib.sha256(
                json.dumps(rows, sort_keys=True).encode()).hexdigest())
    return result


def verify():
    entry = json.loads((PHASE / 'entry.json').read_text())
    for name, digest in entry['protected'].items():
        if sha(ROOT / name) != digest:
            raise ValueError('protected historical path changed: ' + name)
    if git('rev-parse', 'HEAD') != entry['head'] or git('diff', '--cached', '--name-only'):
        raise ValueError('HEAD/index changed')
    freeze_path = PHASE / 'scope_freeze.json'
    if freeze_path.exists():
        freeze = json.loads(freeze_path.read_text())
        for file, key in (('SCOPING.md', 'scoping_sha256'), ('entry.json', 'protected_manifest_sha256'),
                          ('source_hashes.json', 'source_inventory_sha256'), ('equipment-derived.json', 'derived_sha256')):
            if sha(PHASE / file) != freeze[key]:
                raise ValueError('frozen EQ-1 contract changed: ' + file)
        for name, row in freeze['sources'].items():
            if sha(ROOT / name) != row['sha256']:
                raise ValueError('EQ-1 source changed: ' + name)
    return entry


def main():
    target = PHASE / 'entry.json'
    if target.exists():
        raise ValueError('entry already exists')
    prior = load('eq1_prior', ROOT / 'analysis/phase7i2-structure-victory/run_tests.py')
    prior.verify_history()
    prior.implementation_pins()
    names = git('ls-files', '-z').split('\0')
    hashes = {n: sha(ROOT / n) for n in names if n and (ROOT / n).is_file()}
    record = dict(phase='EQ-1', head=git('rev-parse', 'HEAD'),
        branch=git('branch', '--show-current'), status=git('status', '--porcelain=v1', '--untracked-files=all'),
        index=git('diff', '--cached', '--name-only'), tracked_hashes=hashes,
        protected={n: h for n, h in hashes.items() if n.startswith(('analysis/', 'tools/')) or '/tests/' in n},
        prior_pins_verified=True, starting_database_running=False,
        database_start='Initial status failed; retained cluster started without reset.',
        committed_prerequisites={'7I-2': git('rev-parse', 'b5602c1'), 'P4': git('rev-parse', '85d3942')},
        authority='Owner requested execution of MSW_EQ1_SOL_SCOPE_IMPLEMENT_PROMPT.md.',
        stale_docs='HANDOFF/ROADMAP describe uncommitted 7I-2; live Git proves both prerequisites committed.')
    (PHASE / 'database-before.json').write_text(json.dumps(database(), indent=2) + '\n')
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(head=record['head'], protected=len(record['protected']), prior_pins_verified=True)))


if __name__ == '__main__':
    main()
