"""Audit the corrected 7I-2 candidate (v2 of publication_audit.py; Sol's record is kept).

Differences: the successor module is test_phase7i2_contracts_v2.py (v1 is preserved under
checkpoints/), and the record is publication-audit-correction.json."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from preflight import ROOT, PHASE
from run_tests import verify_history


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, stderr=subprocess.DEVNULL).decode().strip()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--record', action='store_true')
    args = cli.parse_args()
    freeze = verify_history()
    assert git('rev-parse', 'HEAD') == '3b47b2a0936a527c448855bd562278973ee9361b'
    assert not git('diff', '--cached', '--name-only'), 'index changed'
    changed = git('diff', '--name-only').splitlines()
    allowed = {'HANDOFF.md', 'ROADMAP.md', 'server/combat_gateway/README.md',
        'server/combat_gateway/building_entities.py', 'server/combat_gateway/combat_damage.py',
        'server/combat_gateway/match_end.py', 'server/combat_gateway/match_runtime.py',
        'server/combat_gateway/paired_match.py', 'server/combat_gateway/static_world.py',
        'server/combat_gateway/tower_combat.py'}
    assert set(changed) <= allowed, 'unexpected tracked change'
    paths = {ROOT/name for name in changed}
    paths.update(p for p in PHASE.rglob('*') if p.is_file() and 'private' not in p.parts
                 and '__pycache__' not in p.parts and p.name not in ('publication-audit.json', 'publication-audit-correction.json'))
    paths.update(ROOT/name for name in ('server/combat_gateway/structure_combat.py',
        'server/combat_gateway/structure_data.json',
        'server/combat_gateway/tests/test_phase7i2_structure.py',
        'server/combat_gateway/tests/test_phase7i2_contracts_v2.py'))
    known = []
    for path in (PHASE/'private/client0/Documents/project-guest-v1',
                 PHASE/'private/client0/account-registry.txt'):
        if path.exists():
            known.append(path.read_bytes().strip())
    credentials = json.loads((ROOT/'.local/postgres/credentials.json').read_text())
    known.extend(str(v).encode() for v in credentials.values())
    patterns = [rb'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----',
                rb'postgres(?:ql)?://[^\s:\"\']+:[^\s@\"\']+@',
                rb'(?:api[_-]?key|access[_-]?token|password)\s*[:=]\s*[\"\'][A-Za-z0-9+/=_-]{24,}']
    for path in sorted(paths):
        assert path.suffix.lower() in ('.py', '.md', '.json'), 'unexpected publication file type'
        body = path.read_bytes()
        assert not any(value and len(value) > 10 and value in body for value in known), \
            'retained private value in '+str(path.relative_to(ROOT))
        assert not any(re.search(pattern, body, re.I) for pattern in patterns), \
            'secret-like literal in '+str(path.relative_to(ROOT))
    private = [str(p.relative_to(ROOT)).replace('\\','/') for p in (PHASE/'private').rglob('*') if p.is_file()]
    ignored = subprocess.run(['git','check-ignore','-z','--stdin'], cwd=ROOT,
        input=('\0'.join(private)+'\0').encode(), capture_output=True, check=False)
    assert set(ignored.stdout.decode().strip('\0').split('\0')) == set(private), \
        'private evidence not ignored'
    assert not any('/private/' in p for p in git('ls-files', str(PHASE.relative_to(ROOT))).splitlines())
    hashes = {str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(paths)}
    record = dict(phase='7I-2', label='correction', verdict='PASS', protected_historical_paths=len(freeze['protected']),
        recovered_sources_and_scope_verified=True, index_clean=True,
        native_sha256='63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f',
        private_files_ignored=len(private), retained_secret_values_found=0,
        secret_literal_findings=0, proprietary_files_in_public_candidate=0,
        unrelated_untracked_exclusion='analysis/research/',
        candidate_public_sha256=hashes)
    if args.record:
        target = PHASE/'publication-audit-correction.json'
        assert not target.exists(), 'fresh publication audit required'
        target.write_text(json.dumps(record, indent=2)+'\n')
    print('PASS:',len(hashes),'public candidate files;',len(private),'private files ignored;',
          len(freeze['protected']),'historical paths unchanged; clean index; zero secret findings')


if __name__ == '__main__':
    main()
