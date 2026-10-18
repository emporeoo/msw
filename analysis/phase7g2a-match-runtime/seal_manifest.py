"""Seal the 7G-2A manifests: preserved evidence, implementation and changed files.

``preserved_hashes.json`` must never change again in this phase. It covers the
accepted historical tests and evidence, the accepted 7G-2 scoping artifacts and
the sealed pre-change golden baseline.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PHASE = ROOT / 'analysis/phase7g2a-match-runtime'

PRODUCTION = (
    'server/combat_gateway/match_runtime.py',
    'server/combat_gateway/gameplay_start.py',
    'server/combat_gateway/paired_match.py',
    'server/combat_gateway/static_world.py',
    'server/combat_gateway/combat_damage.py',
    'server/combat_gateway/building_entities.py',
    'server/combat_gateway/match_end.py',
    'server/combat_gateway/gateway.py',
)

NEW_TESTS = ('server/combat_gateway/tests/test_phase7g2a_runtime.py',)

TOOLS = (
    'analysis/phase7g2a-match-runtime/golden_replay.py',
    'analysis/phase7g2a-match-runtime/compare_golden.py',
    'analysis/phase7g2a-match-runtime/seal_prechange.py',
    'analysis/phase7g2a-match-runtime/seal_manifest.py',
    'analysis/phase7g2a-match-runtime/seal_supersession.py',
    'analysis/phase7g2a-match-runtime/run_tests.py',
    'analysis/phase7g2a-match-runtime/secret_audit.py',
)

SUPERSESSION = 'analysis/phase7g2a-match-runtime/test_supersession.json'
HISTORICAL = ('analysis/phase7g2a-match-runtime/historical/original_hashes.json',
              'analysis/phase7g2a-match-runtime/historical/manifest_updates.json',
              'analysis/phase7g2a-match-runtime/historical/test_peer_layers_pre7g2a.py')

DOCS = ('HANDOFF.md', 'ROADMAP.md', 'ARCHITECTURE.md')

EVIDENCE_GLOBS = (
    'analysis/phase7g1-match-end/*.json',
    'analysis/phase7g1-match-end/*.md',
    'analysis/phase7f2-organic-basic-attack/*.json',
    'analysis/phase7f1-direct-damage/*.json',
    'analysis/phase7g2-scheduler-economy/SCOPING.md',
    'analysis/phase7g2-scheduler-economy/source_hashes.json',
    'analysis/phase7g2-scheduler-economy/derived_economy.json',
    'analysis/phase7g2a-match-runtime/checkpoints/prechange/traces.json',
    'analysis/phase7g2a-match-runtime/checkpoints/prechange/manifest.json',
)


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def relative(path):
    return path.relative_to(ROOT).as_posix()


def accepted_tests():
    paths = []
    for directory in ('server/combat_gateway/tests', 'server/dev_gateway/tests',
                      'server/persistence/tests'):
        for path in sorted((ROOT / directory).glob('*.py')):
            if relative(path) in NEW_TESTS:
                continue
            paths.append(relative(path))
    return paths


def evidence():
    paths = set()
    for pattern in EVIDENCE_GLOBS:
        for path in sorted(ROOT.glob(pattern)):
            if path.is_file():
                paths.add(relative(path))
    return sorted(paths)


def write(name, mapping):
    (PHASE / name).write_text(json.dumps(mapping, indent=1, sort_keys=True) + '\n')
    return len(mapping)


def git(*args):
    return subprocess.run(('git', *args), cwd=ROOT, capture_output=True, text=True,
                          check=True).stdout


def superseded():
    """Paths whose accepted bytes changed under the owner-approved supersession."""
    record = json.loads((PHASE / 'test_supersession.json').read_text())
    declared = {record['target']: (record['original_sha256'], record['current_sha256'],
                                   record['historical_copy'], record['historical_copy_sha256'])}
    for path, entry in record['manifests'].items():
        declared[path] = (entry['original_sha256'], entry['current_sha256'],
                          entry['historical_copy'], entry['historical_copy_sha256'])
    return declared


def main():
    declared = superseded()
    preserved = {}
    for path in accepted_tests() + evidence() + list(HISTORICAL) + sorted(declared):
        if path in declared:
            original, current, copy, copy_hash = declared[path]
            if digest(path) != current:
                raise SystemExit('superseded file does not match its declared current hash: ' + path)
            if digest(copy) != copy_hash or copy_hash != original:
                raise SystemExit('historical copy does not match the original hash: ' + copy)
            preserved[path] = original
            continue
        preserved[path] = digest(path)
    print('preserved', write('preserved_hashes.json', preserved))
    implementation = {path: digest(path) for path in PRODUCTION + NEW_TESTS + TOOLS}
    print('implementation', write('implementation_hashes.json', implementation))
    changed = []
    for line in git('status', '--porcelain=v1').splitlines():
        status, path = line[:2].strip(), line[3:].strip()
        if path.endswith('/'):
            for child in sorted((ROOT / path).rglob('*')):
                if child.is_file() and '__pycache__' not in child.parts:
                    changed.append(dict(status=status or 'untracked', path=relative(child)))
        else:
            changed.append(dict(status=status, path=path))
    document = dict(head=git('rev-parse', 'HEAD').strip(), files=changed)
    print('changed', write('changed_files.json', document))
    print(json.dumps(dict(preserved=len(preserved), implementation=len(implementation),
                          changed=len(changed)), sort_keys=True))


if __name__ == '__main__':
    sys.exit(main())
