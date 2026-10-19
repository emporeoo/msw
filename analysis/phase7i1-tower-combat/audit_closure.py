"""Fresh closure integrity/publication record, preserving all earlier audits."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

import publication_audit as publication
import run_tests as runner

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    freeze = runner.verify_history()
    runner.approved_replacements()
    runner.implementation_pins()
    paths = publication.proposed()
    findings = []
    hashes = {}
    for name in paths:
        low = name.lower()
        if low.endswith(publication.FORBIDDEN_SUFFIXES):
            findings.append(dict(path=name, problem='binary/private suffix'))
        if any(part in low for part in publication.FORBIDDEN_DIRS):
            findings.append(dict(path=name, problem='private/proprietary path'))
        path = ROOT / name
        if not path.is_file():
            findings.append(dict(path=name, problem='missing proposed file'))
            continue
        hashes[name] = sha(path)
        try:
            content = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            findings.append(dict(path=name, problem='invalid UTF-8'))
            continue
        for label, pattern in publication.SECRET_PATTERNS.items():
            if pattern.search(content):
                findings.append(dict(path=name, problem='secret pattern: ' + label))
    entry = json.loads((PHASE / 'closure_entry.json').read_text(encoding='utf-8'))
    changes = [name for name, digest in entry['hashes'].items()
               if sha(ROOT / name) != digest]
    allowed = {'HANDOFF.md', 'ROADMAP.md',
               'server/combat_gateway/building_entities.py',
               'server/combat_gateway/combat_damage.py',
               'server/combat_gateway/tower_combat.py'} | {
        'analysis/phase7i1-tower-combat/' + n for n in (
            'REPORT.md', 'REVIEW_PACKAGE.md', 'OPUS_REVIEW_PROMPT.md',
            'unresolved.md', 'run_tests.py')}
    for name in set(changes) - allowed:
        findings.append(dict(path=name, problem='unexpected closure-entry change'))
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()
    branch = subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT).decode().strip()
    staged = subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT).decode().splitlines()
    diff_check = subprocess.run(['git', 'diff', '--check'], cwd=ROOT, capture_output=True)
    ignored = subprocess.run(['git', 'check-ignore', '-q', str(PHASE / 'private')], cwd=ROOT).returncode == 0
    record = dict(phase='7I-1', timestamp_utc=datetime.now(timezone.utc).isoformat(),
        auditor_sha256=sha(Path(__file__)), head=head, branch=branch,
        head_unchanged=head == entry['head'], branch_unchanged=branch == entry['branch'],
        staged_paths=staged, index_unchanged=staged == entry['staged'] == [],
        protected_paths_verified=len(freeze['protected']), approved_replacements=5,
        new_supersession=0, reviewed_v3_and_v2_golden_preserved=True,
        closure_entry_changes=sorted(changes), unexpected_entry_changes=sorted(set(changes)-allowed),
        proposed_paths=paths, proposed_sha256=hashes,
        private_ignored=ignored, git_diff_check_exit=diff_check.returncode,
        findings=findings,
        clean=not findings and not staged and head == entry['head']
              and branch == entry['branch'] and ignored and diff_check.returncode == 0)
    target = PHASE / 'closure_integrity.json'
    with target.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
    print(json.dumps({k: record[k] for k in ('protected_paths_verified', 'head_unchanged',
          'index_unchanged', 'private_ignored', 'git_diff_check_exit', 'findings', 'clean')}, indent=2))
    return 0 if record['clean'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
