"""Verify inherited evidence and record the owner's clean-tree exception."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def main():
    if (OUT / 'prerequisites.json').exists():
        raise ValueError('preflight baseline already recorded')
    head = git('rev-parse', 'HEAD').decode().strip()
    if head != '20fa26e829a6946b6977dbc38dac73acdfb25622':
        raise ValueError('unexpected baseline commit')
    dirty = git('diff', '--name-only', 'HEAD').decode().splitlines()
    if dirty != ['HANDOFF.md']:
        raise ValueError(('unexpected tracked changes', dirty))
    pins = {}
    for relative in (
        'phase7d1-dynamic-collision/baseline_test_hashes.json',
        'phase7c8-sync/historical_test_hashes.json',
        'phase7d2-removal-lifecycle/closure7d1_test_hashes.json',
        'phase7e1-combat-entity-lifecycle/closure7d2_test_hashes.json',
        'phase7e1-combat-entity-lifecycle/source_hashes.json',
        'phase7e1-combat-entity-lifecycle/data_hashes.json',
        'next-combat-scope/source_hashes.json',
    ):
        manifest = json.loads((ROOT / 'analysis' / relative).read_text())
        values = manifest.get('files', manifest)
        for name, value in values.items():
            expected = value['sha256'] if isinstance(value, dict) else value
            if sha((ROOT / name).read_bytes()) != expected:
                raise ValueError(('inherited hash mismatch', relative, name))
        pins[relative] = len(values)
    inherited = git('ls-files', 'analysis/phase7e1-combat-entity-lifecycle').decode().splitlines()
    for name in inherited:
        if git('hash-object', '--path=' + name, name).strip() != git('rev-parse', 'HEAD:' + name).strip():
            raise ValueError(('accepted evidence differs from commit', name))
    private = OUT / 'private'
    private.mkdir(exist_ok=True)
    handoff = (ROOT / 'HANDOFF.md').read_bytes()
    (private / 'HANDOFF.preexisting.md').write_bytes(handoff)
    diff = git('diff', '--no-ext-diff', 'HEAD', '--', 'HANDOFF.md')
    (OUT / 'preexisting_handoff.diff').write_bytes(diff)
    source = json.loads((ROOT / 'analysis/next-combat-scope/source_hashes.json').read_text())['files']
    lock = {name: value for name, value in source.items() if name.startswith('recovered-client/')}
    accepted = json.loads((ROOT / 'analysis/phase7e1-combat-entity-lifecycle/source_hashes.json').read_text())
    lock.update(accepted)
    (OUT / 'source_hashes.json').write_text(json.dumps(lock, indent=2) + '\n')
    tests = git('ls-files', 'server/*/tests/*', 'analysis/*/*test*hashes.json').decode().splitlines()
    tests = {name: sha((ROOT / name).read_bytes()) for name in tests}
    (OUT / 'inherited_test_hashes.json').write_text(json.dumps(tests, indent=2) + '\n')
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), baseline_commit=head,
        phase7e1_committed=True, accepted_evidence_files_unchanged=len(inherited), verified_manifests=pins,
        commit_comparison='Git clean filters account for the existing LF-index/CRLF-worktree checkout; '
                          'inherited manifest hashes also checked against actual working bytes.',
        tracked_changes=dirty, clean_tracked_tree=False, exception_authorized_by_owner=True,
        exception='Proceed despite HANDOFF.md documentation-only committed-status correction. '
                  'Preserve its existing modification exactly; distinguish all implementation changes.',
        handoff_preexisting_sha256=sha(handoff), handoff_head_sha256=sha(git('show', 'HEAD:HANDOFF.md')),
        preexisting_diff_sha256=sha(diff), recovered_python_executed=False,
        tests_rerun=False, device_touched=False, database_touched=False)
    (OUT / 'prerequisites.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
