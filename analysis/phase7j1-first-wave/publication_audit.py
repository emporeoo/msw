"""Audit the scoped public candidate and verify ignored raw evidence without publishing secrets."""
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

import preflight

PHASE, ROOT = preflight.PHASE, preflight.ROOT
spec = importlib.util.spec_from_file_location('j1_prior_publication_patterns',
    ROOT / 'analysis/phase7j0-native-movement/publication_audit.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def main():
    label = sys.argv[1]
    if not re.fullmatch('[a-z0-9-]+', label):
        raise ValueError('safe fresh audit label required')
    target = PHASE / ('publication-audit-' + label + '.json')
    if target.exists():
        raise ValueError('fresh audit label required')
    entry = preflight.verify()
    public = [p for p in PHASE.rglob('*') if p.is_file() and 'private' not in p.parts
              and '__pycache__' not in p.parts and not p.name.startswith('publication-audit-')]
    changed = subprocess.check_output(['git', 'diff', '--name-only'], cwd=ROOT).decode().splitlines()
    extras = [ROOT / name for name in changed]
    extras += list((ROOT / 'server/combat_gateway').glob('wave*'))
    extras += list((ROOT / 'server/combat_gateway').glob('soldier*'))
    scanned = sorted(set(public + extras))
    secrets = []
    config = ROOT / '.local/postgres/credentials.json'
    if config.exists():
        secrets += [v for v in json.loads(config.read_text()).values() if isinstance(v, str) and len(v) > 10]
    for name in ('project-guest-v1', 'account-registry.txt'):
        for path in (PHASE / 'private').rglob(name):
            secrets.append(path.read_text().strip())
    findings = []
    inherited_literals = []
    for path in scanned:
        if path.suffix not in ('.py', '.md', '.json'):
            findings.append(dict(file=path.relative_to(ROOT).as_posix(), reason='unexpected public file type'))
            continue
        raw = path.read_bytes()
        for pattern, reason in prior.PATTERNS:
            matches = list(re.finditer(pattern, raw, re.I))
            if matches:
                name = path.relative_to(ROOT).as_posix()
                inherited = subprocess.run(['git', 'show', 'HEAD:' + name], cwd=ROOT,
                                           capture_output=True).stdout
                if reason == 'private network address' and all(m.group() in inherited for m in matches):
                    inherited_literals.append(dict(file=name, reason=reason,
                        classification='Existing operational examples present at entry HEAD; no new literal.'))
                else:
                    findings.append(dict(file=name, reason=reason))
        if any(value and value.encode() in raw for value in secrets):
            findings.append(dict(file=path.relative_to(ROOT).as_posix(), reason='retained private value'))
    private = [p.relative_to(ROOT).as_posix() for p in (PHASE / 'private').rglob('*') if p.is_file()]
    ignored = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
        input=('\0'.join(private) + '\0').encode(), capture_output=True)
    ignored_set = set(ignored.stdout.decode().strip('\0').split('\0'))
    unignored = sorted(set(private) - ignored_set)
    staged = subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT).decode().splitlines()
    allowed = set(preflight.supersessions()) | {'HANDOFF.md', 'ROADMAP.md'}
    if set(changed) - allowed:
        raise ValueError('unscoped tracked changes: ' + repr(sorted(set(changed) - allowed)))
    record = dict(verdict='PASS' if not findings and not unignored and not staged else 'FAIL',
        label=label, scanned_public_files=len(scanned), findings=findings,
        inherited_operational_literals=inherited_literals,
        private_files=len(private), private_files_all_ignored=not unignored,
        unignored_private=unignored, index_empty=not staged,
        protected_paths_verified=len(entry['protected']),
        preserved_7j0_files=len(entry['j0_files']),
        scoped_existing_production_successors=sorted(preflight.supersessions()),
        candidate_sha256={p.relative_to(ROOT).as_posix(): preflight.sha(p) for p in scanned},
        stage_commit_push_performed=False)
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({k: record[k] for k in ('verdict', 'scanned_public_files', 'findings',
        'private_files_all_ignored', 'index_empty', 'preserved_7j0_files')}))


if __name__ == '__main__':
    main()
