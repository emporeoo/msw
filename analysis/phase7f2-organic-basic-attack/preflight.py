"""Record the accepted baseline before 7F-2 production edits."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
BASELINE = '43610220b134c4ef8682dc51fe90df3385257960'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode().strip()


def main():
    if (OUT / 'prerequisites.json').exists():
        raise ValueError('baseline already recorded')
    assert git('rev-parse', 'HEAD') == BASELINE
    assert git('diff', '--name-only', 'HEAD').splitlines() == ['HANDOFF.md']
    assert not git('diff', '--cached', '--name-only')
    verified = {}
    manifests = [ROOT / 'analysis/phase7f1-direct-damage' / (name + '_hashes.json')
                 for name in ('source', 'data', 'tool', 'implementation', 'inherited_test', 'observer')]
    manifests.append(ROOT / 'analysis/next-basic-attack-scope/source_hashes.json')
    for path in manifests:
        entries = json.loads(path.read_text())
        if path.name == 'observer_hashes.json':
            entries = {
                'analysis/phase7f1-direct-damage/client_observer.py': entries['source_sha256'],
                'analysis/phase7f1-direct-damage/private/client0/observer.nxs': entries['observer_sha256'],
            }
        for name, value in entries.items():
            expected = value['sha256'] if isinstance(value, dict) else value
            assert digest(ROOT / name) == expected, (path.name, name)
        verified[str(path.relative_to(ROOT))] = len(entries)
    closure = git('ls-files', 'analysis/phase7f1-direct-damage').splitlines()
    for name in closure:
        assert git('hash-object', '--path=' + name, name) == git('rev-parse', 'HEAD:' + name), name
    records = [json.loads((ROOT / 'analysis/phase7f1-direct-damage' / name).read_text())
               for name in ('tests.json', 'tests-review.json')]
    for record in records:
        assert record['tests_run'] == 418 and record['successful_tests'] == 417
        assert len(record['expected_failures']) == 1 and record['passed']
    tracked = git('ls-files').splitlines()
    forbidden = [name for name in tracked if '/private/' in name or name.startswith((
        'apk/', 'obb/', 'extracted-', 'unpacked/', 'dump/', 'recovered-client/', 'revival'))
        or name.lower().endswith(('.apk', '.obb', '.npk', '.so', '.pcap', '.pcapng'))]
    assert not forbidden, forbidden
    private = OUT / 'private'
    private.mkdir(exist_ok=True)
    (private / 'HANDOFF.preexisting.md').write_bytes((ROOT / 'HANDOFF.md').read_bytes())
    (OUT / 'preexisting_handoff.diff').write_text(git('diff', '--no-ext-diff', 'HEAD', '--', 'HANDOFF.md') + '\n')
    tests = git('ls-files', 'server/*/tests/*', 'analysis/*/*test*hashes.json').splitlines()
    (OUT / 'inherited_test_hashes.json').write_text(json.dumps(
        {name: digest(ROOT / name) for name in tests}, indent=2) + '\n')
    sources = {}
    for path in (manifests[0], manifests[-1]):
        sources.update(json.loads(path.read_text()))
    (OUT / 'source_hashes.json').write_text(json.dumps(sources, indent=2) + '\n')
    evidence = {name: digest(ROOT / name) for name in closure}
    (OUT / 'baseline_evidence_hashes.json').write_text(json.dumps(evidence, indent=2) + '\n')
    record = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), baseline_commit=BASELINE,
        verified_manifests=verified, accepted_closure_files=len(closure), baseline_tests=418,
        baseline_pass=417, intentional_expected_failures=1, baseline_rerun=False,
        preexisting_tracked=['HANDOFF.md'], preexisting_untracked=['analysis/next-basic-attack-scope/'],
        preexisting_handoff_sha256=digest(ROOT / 'HANDOFF.md'), staged_files=0,
        prohibited_tracked_files=0, inherited_test_files=len(tests),
        attached_scope_matches=digest(ROOT / 'analysis/next-basic-attack-scope/SCOPING.md') == digest(
            ROOT / '.codex-remote-attachments/01a148b4-b8e1-7ab2-b110-475b79d1f75d/aa82ab8b-5860-4a01-9b5e-6b843801443e/2-SCOPING.md'),
        recovered_python_executed=False, database_touched=False, device_touched=False)
    (OUT / 'prerequisites.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
