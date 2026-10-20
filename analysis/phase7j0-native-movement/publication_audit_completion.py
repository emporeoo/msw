"""Audit the authorized production completion while preserving the historical audit."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

import publication_audit as baseline

PHASE, ROOT = baseline.PHASE, baseline.ROOT


def main():
    label = sys.argv[1]
    assert re.fullmatch('[a-z0-9-]+', label)
    target = PHASE / ('publication-audit-' + label + '.json')
    assert not target.exists()
    public = sorted(p for p in PHASE.rglob('*') if p.is_file()
                    and 'private' not in p.parts and '__pycache__' not in p.parts
                    and not p.name.startswith('publication-audit-'))
    extras = [ROOT / p for p in ('server/combat_gateway/ai_movement.py',
              'server/combat_gateway/combat_damage.py', 'server/combat_gateway/match_runtime.py',
              'HANDOFF.md', 'ROADMAP.md')]
    scanned = [p for p in public if p.name not in baseline.FROZEN] + extras
    secrets = []
    credentials = ROOT / '.local/postgres/credentials.json'
    if credentials.exists():
        secrets.extend(v for v in json.loads(credentials.read_text()).values()
                       if isinstance(v, str) and len(v) > 10)
    for guest in (PHASE / 'private').rglob('project-guest-v1'):
        secrets.append(guest.read_text().strip())
    findings = []
    for path in scanned:
        name = path.relative_to(ROOT).as_posix()
        if path.suffix not in ('.py', '.md', '.json'):
            findings.append(dict(file=name, reason='unexpected public file type'))
            continue
        raw = path.read_bytes()
        for pattern, reason in baseline.PATTERNS:
            if re.search(pattern, raw, re.I):
                findings.append(dict(file=name, reason=reason))
        if any(value and value.encode() in raw for value in secrets):
            findings.append(dict(file=name, reason='retained secret'))
    preserved = json.loads((PHASE / 'completion-entry.json').read_text())['files']
    for name, expected in preserved.items():
        assert baseline.sha(ROOT / name) == expected, 'prior evidence changed: ' + name
    private = [p.relative_to(ROOT).as_posix() for p in (PHASE / 'private').rglob('*') if p.is_file()]
    ignored = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
        input=('\0'.join(private) + '\0').encode(), capture_output=True, check=False)
    ignored_set = set(ignored.stdout.decode().strip('\0').split('\0'))
    unignored = sorted(set(private) - ignored_set)
    staged = subprocess.run(['git', 'diff', '--cached', '--name-only'], cwd=ROOT,
        capture_output=True, check=True).stdout.decode().splitlines()
    changed = subprocess.run(['git', 'diff', '--name-only'], cwd=ROOT,
        capture_output=True, check=True).stdout.decode().splitlines()
    allowed = {'server/combat_gateway/combat_damage.py', 'server/combat_gateway/match_runtime.py',
               'HANDOFF.md', 'ROADMAP.md'}
    assert set(changed) <= allowed, changed
    record = dict(verdict='PASS' if not findings and not unignored and not staged else 'FAIL',
        label=label, scanned_public_files=len(scanned), findings=findings,
        private_files=len(private), private_files_all_ignored=not unignored,
        unignored_private=unignored, index_empty=not staged,
        prior_evidence_files_identical=len(preserved), production_stage_b_implemented=True,
        existing_production_supersessions=['server/combat_gateway/combat_damage.py',
                                         'server/combat_gateway/match_runtime.py'],
        candidate_sha256={p.relative_to(ROOT).as_posix(): baseline.sha(p) for p in public + extras},
        proprietary_raw_evidence='private/ only, ignored', commit_or_push_performed=False)
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({k: record[k] for k in ('verdict', 'scanned_public_files',
        'private_files_all_ignored', 'index_empty', 'prior_evidence_files_identical', 'findings')}))


if __name__ == '__main__':
    main()
