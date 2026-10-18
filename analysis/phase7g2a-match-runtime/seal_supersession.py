"""Record the owner-approved supersession of one accepted paired test.

Inputs (written before the edit): ``historical/original_hashes.json`` and
``historical/manifest_updates.json``. Output: ``test_supersession.json``, the
single declaration that lets the phase runner accept a changed accepted-test hash
without weakening any other pin.
"""
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PHASE = ROOT / 'analysis/phase7g2a-match-runtime'
HIST = PHASE / 'historical'

AUTHORIZATION = (
    "Owner message, 2026-10-18: \"I authorize Option 1 for the `test_peer_layers` conflict. "
    "Proceed with these conditions: 1. Make the smallest necessary change to the existing test "
    "so the peer's position is updated before the shared match frame advances, not after it has "
    "already been generated. 2. Preserve the original test and its hash as historical evidence. "
    "Document this as an owner-approved test supersession, explaining why the old expectation "
    "conflicts with the new authoritative scheduler.\""
)


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def main():
    original = json.loads((HIST / 'original_hashes.json').read_text())
    updates = json.loads((HIST / 'manifest_updates.json').read_text())
    target = original['target']
    before = (HIST / 'test_peer_layers_pre7g2a.py').read_text().splitlines(keepends=True)
    after = (ROOT / target).read_text().splitlines(keepends=True)
    diff = ''.join(difflib.unified_diff(before, after, 'a/' + target, 'b/' + target, n=3))
    record = dict(
        phase='7G-2A',
        kind='owner-approved supersession of one accepted paired test',
        owner_authorization=AUTHORIZATION,
        target=target,
        original_sha256=original['original_sha256'],
        current_sha256=digest(target),
        historical_copy=original['historical_copy'],
        historical_copy_sha256=original['historical_copy_sha256'],
        reason=(
            'One match clock makes the 1 s/7 s intro-layer transition a match event: the first '
            'session poll advances the shared frame and generates both lanes\' layer frames. The '
            'pre-7G-2A test wrote the peer position between the two sessions\' polls and expected '
            'it inside the already-generated frame, which only held while each session advanced its '
            'own loop. Resolving the position at drain time instead would make frame bytes depend on '
            'drain order and let a later advance rewrite an earlier frame.'),
        test_body_change=(
            'Split the per-deadline loop into a position-write pass followed by a poll pass, so both '
            'lanes are current before the shared frame advances. Assertions, fixture, expected '
            'values and the replication half are unchanged.'),
        production_changed_for_this_test=False,
        diff=diff,
        manifests={},
    )
    steps = {step['path']: step for step in updates['steps']}
    for path, info in sorted(updates['before'].items()):
        record['manifests'][path] = dict(
            original_sha256=info,
            current_sha256=digest(path),
            historical_copy=original['manifests'][path]['historical_copy'],
            historical_copy_sha256=original['manifests'][path]['original_sha256'],
            entries_changed=steps[path]['changed'] if path in steps else {})
    (PHASE / 'test_supersession.json').write_text(json.dumps(record, indent=1, sort_keys=True) + '\n')
    print(json.dumps(dict(target=target, original=record['original_sha256'][:16],
                          current=record['current_sha256'][:16],
                          manifests=len(record['manifests'])), sort_keys=True))


if __name__ == '__main__':
    main()
