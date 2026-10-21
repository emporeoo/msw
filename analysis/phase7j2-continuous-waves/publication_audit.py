"""Audit this phase's public candidate and ignored raw evidence without printing secrets."""
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

import preflight

PHASE, ROOT = preflight.PHASE, preflight.ROOT
spec = importlib.util.spec_from_file_location('j2_publication_patterns',
    ROOT / 'analysis/phase7j0-native-movement/publication_audit.py')
prior = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prior)


def git(*args, input=None):
    return subprocess.run(['git', *args], cwd=ROOT, input=input, capture_output=True, check=True).stdout


def secret_probes():
    values, coverage = set(), {}
    credentials = ROOT / '.local/postgres/credentials.json'
    if credentials.exists():
        data = json.loads(credentials.read_text(encoding='utf-8'))
        values.update(value.encode() for value in data.values() if isinstance(value, str) and len(value) > 10)
    coverage['database_secret_values'] = len(values)
    for filename in ('project-guest-v1', 'account-registry.txt'):
        paths = sorted((PHASE / 'private').rglob(filename))
        coverage[filename + '_files'] = len(paths)
        for path in paths:
            raw = path.read_bytes()
            values.update(value for value in (raw, raw.strip()) if len(value) > 10)
    return values, coverage


def main():
    if len(sys.argv) != 2 or not re.fullmatch('[a-z0-9-]+', sys.argv[1]):
        raise ValueError('safe fresh audit label required')
    label = sys.argv[1]
    target = PHASE / ('publication-audit-' + label + '.json')
    if target.exists():
        raise ValueError('fresh audit label required')
    entry = preflight.verify()
    public = [path for path in PHASE.rglob('*') if path.is_file()
              and 'private' not in path.parts and '__pycache__' not in path.parts
              and not path.name.startswith('publication-audit-')]
    changed = git('diff', '--name-only').decode().splitlines()
    untracked_server = git('ls-files', '--others', '--exclude-standard', '--', 'server').decode().splitlines()
    extras = [ROOT / name for name in changed + untracked_server]
    extras += [ROOT / name for name in ('HANDOFF.md', 'ROADMAP.md', 'server/combat_gateway/README.md')]
    scanned = sorted(set(public + [path for path in extras if path.is_file()]))
    secrets, coverage = secret_probes()
    findings, inherited_literals = [], []
    if not all(coverage.values()):
        findings.append(dict(file='private probe coverage', reason='required retained secret probe missing'))
    for path in scanned:
        name = path.relative_to(ROOT).as_posix()
        if path.suffix not in ('.py', '.md', '.json'):
            findings.append(dict(file=name, reason='unexpected public file type'))
            continue
        raw = path.read_bytes()
        for pattern, reason in prior.PATTERNS:
            matches = list(re.finditer(pattern, raw, re.I))
            if not matches:
                continue
            baseline = subprocess.run(['git', 'show', entry['head'] + ':' + name], cwd=ROOT,
                                      capture_output=True).stdout
            if reason == 'private network address' and all(match.group() in baseline for match in matches):
                inherited_literals.append(dict(file=name, reason=reason,
                    classification='Operational literal already present in this path at entry HEAD.'))
            else:
                findings.append(dict(file=name, reason=reason))
        if re.search(rb'(?m)^# uncompyle6 version', raw):
            findings.append(dict(file=name, reason='raw recovered source header'))
        if any(value in raw for value in secrets):
            findings.append(dict(file=name, reason='retained private value'))
    private = sorted(path.relative_to(ROOT).as_posix() for path in (PHASE / 'private').rglob('*') if path.is_file())
    ignored = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
        input=('\0'.join(private) + '\0').encode(), capture_output=True)
    if ignored.returncode not in (0, 1):
        raise ValueError('private evidence ignore check failed')
    ignored_set = {name for name in ignored.stdout.decode().split('\0') if name}
    unignored = sorted(set(private) - ignored_set)
    staged = git('diff', '--cached', '--name-only').decode().splitlines()
    allowed = set(preflight.supersessions()) | {'HANDOFF.md', 'ROADMAP.md', 'server/combat_gateway/README.md'}
    unscoped = sorted(set(changed) - allowed)
    if unscoped:
        findings.append(dict(file='tracked candidate', reason='unscoped changes', paths=unscoped))
    record = dict(phase='7J-2', verdict='PASS' if not findings and not unignored and not staged else 'FAIL',
        label=label, scanned_public_files=len(scanned), findings=findings,
        retained_secret_probe_coverage=coverage, inherited_operational_literals=inherited_literals,
        private_files=len(private), private_files_all_ignored=not unignored,
        unignored_private=unignored, index_empty=not staged,
        protected_paths_verified=len(entry['protected']), historical_paths_verified=len(entry['historical']),
        preserved_7j0_files=len(preflight.old_entry['j0_files']),
        scoped_existing_production_successors=sorted(preflight.supersessions()),
        candidate_sha256={path.relative_to(ROOT).as_posix(): preflight.sha(path) for path in scanned},
        stage_commit_push_performed=False)
    target.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: record[key] for key in ('verdict', 'scanned_public_files', 'findings',
        'private_files_all_ignored', 'index_empty', 'historical_paths_verified', 'preserved_7j0_files')}))
    return 0 if record['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
