"""Phase 7J-0 read-only entry/integrity checks; never executes recovered gameplay modules.

Deliberately does not call EQ-1 ``preflight.verify()``: that function is HEAD-locked to
``85d3942`` and refuses at the committed EQ-1 HEAD ``e4279e4`` (RESEARCH.md §0). This module
re-verifies the same inherited contracts without the EQ-1 HEAD lock, plus this phase's own
entry, freeze and the two owner-authorized production supersessions
(``OWNER_DECISIONS_ADDENDUM_v1.md`` C1).
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(ROOT))

EQ1 = ROOT / 'analysis/phase-eq1-equipment-core'
I2 = ROOT / 'analysis/phase7i2-structure-victory'
H2 = ROOT / 'analysis/phase7h2-organic-hero-combat'
I1 = ROOT / 'analysis/phase7i1-tower-combat'

# OWNER_DECISIONS_ADDENDUM_v1.md C1: the only two production files 7J-0 may supersede.
SUPERSEDABLE = (
    'server/combat_gateway/combat_damage.py',
    'server/combat_gateway/match_runtime.py',
)
ADDENDUM = 'OWNER_DECISIONS_ADDENDUM_v1.md'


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


def database_running():
    """True when the retained cluster answers; never starts or resets it."""
    try:
        database()
        return True
    except Exception:
        return False


def pin_versions():
    return sorted(PHASE.glob('implementation_pins_v*.json'),
                  key=lambda p: int(p.stem.rsplit('v', 1)[1]))


def supersessions():
    """The current owner-authorized successors, from the newest phase-local manifest."""
    files = pin_versions()
    if not files:
        return {}
    newest = json.loads(files[-1].read_text())
    rows = newest.get('superseded') or {}
    for name, row in rows.items():
        if name not in SUPERSEDABLE:
            raise ValueError('unauthorized production supersession: ' + name)
        if row.get('authorization') != ADDENDUM:
            raise ValueError('supersession without the owner addendum: ' + name)
        if not row.get('original_sha256') or not row.get('resulting_sha256'):
            raise ValueError('incomplete supersession record: ' + name)
    return {name: row['resulting_sha256'] for name, row in rows.items()}


def expected(name, inherited):
    """Resolve one inherited hash through the authorized successor map."""
    return supersessions().get(name, inherited)


def verify_eq1():
    """EQ-1 frozen contract and pins, without EQ-1's HEAD lock."""
    freeze = json.loads((EQ1 / 'scope_freeze.json').read_text())
    for name, key in (('SCOPING.md', 'scoping_sha256'), ('entry.json', 'protected_manifest_sha256'),
                      ('source_hashes.json', 'source_inventory_sha256'),
                      ('equipment-derived.json', 'derived_sha256')):
        if sha(EQ1 / name) != freeze[key]:
            raise ValueError('frozen EQ-1 contract changed: ' + name)
    for name, row in freeze['sources'].items():
        if sha(ROOT / name) != row['sha256']:
            raise ValueError('EQ-1 source changed: ' + name)
    pins = json.loads((EQ1 / 'implementation_pins_v3.json').read_text())['pins']
    for name, digest in pins.items():
        if sha(ROOT / name) != expected(name, digest):
            raise ValueError('EQ-1 implementation pin changed: ' + name)
    return len(pins)


def verify_i2():
    """7I-2 protected history, approved replacements and component seals."""
    prior = load('j0_i2_runner', I2 / 'run_tests.py')
    freeze = prior.verify_history()
    replacements = prior.approved_replacements()
    if len(replacements) != 14:
        raise ValueError('approved historical replacement set changed')
    # The component golden modules import sibling phase modules by bare name.
    added = []
    for folder in (I2, H2, ROOT / 'analysis/phase7h1-hero-death-respawn', I1):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
            added.append(str(folder))
    try:
        for folder, script, seal in ((H2, 'golden_combat.py', 'golden_candidate_v2.json'),
                                     (I1, 'golden_tower.py', 'golden_tower_v2.json')):
            current = load('j0_' + folder.name.replace('-', '_'), folder / script).encoded()
            if current != (folder / seal).read_bytes():
                raise ValueError('historical component golden changed: ' + seal)
    finally:
        for name in added:
            sys.path.remove(name)
    return freeze, prior, replacements


def verify():
    """Every protected hash, the freeze, the addendum and the inherited contracts."""
    entry = json.loads((PHASE / 'entry.json').read_text())
    superseded = supersessions()
    for name, digest in entry['protected'].items():
        if sha(ROOT / name) != expected(name, digest):
            raise ValueError('protected historical path changed: ' + name)
    for name, digest in entry['production'].items():
        if sha(ROOT / name) != expected(name, digest):
            raise ValueError('production path changed without authorization: ' + name)
    for name in superseded:
        if name not in entry['production']:
            raise ValueError('superseded path is not an entry production path: ' + name)
    if git('rev-parse', 'HEAD') != entry['head'] or git('diff', '--cached', '--name-only'):
        raise ValueError('HEAD/index changed')
    freeze = json.loads((PHASE / 'scope_freeze_final.json').read_text())
    for name, digest in freeze['files'].items():
        if sha(PHASE / name) != digest:
            raise ValueError('frozen 7J-0 file changed: ' + name)
    if not (PHASE / ADDENDUM).is_file():
        raise ValueError('owner addendum missing')
    verify_eq1()
    verify_i2()
    return entry


def write_entry(running=None):
    """Record the implementation entry; never overwrite the research ``entry.json``.

    ``running`` is the state observed at entry. It is passed explicitly because the
    cluster is started (without reset) before this record is written; the entry state is
    what the preflight actually saw.
    """
    target = PHASE / 'implementation-entry.json'
    if target.exists():
        raise ValueError('implementation entry already recorded')
    if running is None:
        running = database_running()
    record = dict(phase='7J-0 implementation', head=git('rev-parse', 'HEAD'),
                  branch=git('branch', '--show-current'),
                  status=git('status', '--porcelain=v1', '--untracked-files=all'),
                  index=git('diff', '--cached', '--name-only'),
                  starting_database_running=running,
                  database_start=('Retained cluster already healthy; nothing started.'
                                  if running else
                                  'Initial status failed; retained cluster started without reset.'),
                  owner_addendum=ADDENDUM, owner_addendum_sha256=sha(PHASE / ADDENDUM),
                  supersedable=list(SUPERSEDABLE),
                  authority='Owner approved D1-D4 plus addendum v1 C1-C4 in this session.',
                  eq1_runner_state='EQ-1 preflight.verify is HEAD-locked and is not called')
    target.write_text(json.dumps(record, indent=2) + '\n')
    if running:
        (PHASE / 'database-before.json').write_text(json.dumps(database(), indent=2) + '\n')
    print(json.dumps(dict(head=record['head'], database_running=running,
                          addendum=record['owner_addendum_sha256'][:16])))
    return record


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else 'verify'
    if action == 'entry':
        write_entry(running=(sys.argv[2] == 'running') if len(sys.argv) > 2 else None)
    elif action == 'verify':
        entry = verify()
        print(json.dumps(dict(head=entry['head'], protected=len(entry['protected']),
                              production=len(entry['production']),
                              superseded=len(supersessions()))))
    elif action == 'database':
        (PHASE / 'database-before.json').write_text(json.dumps(database(), indent=2) + '\n')
        print(json.dumps(database()))
    else:
        raise ValueError(action)


if __name__ == '__main__':
    main()
