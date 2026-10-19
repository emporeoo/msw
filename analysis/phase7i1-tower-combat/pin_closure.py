"""Create v4 closure pins without overwriting any prior manifest or reviewed contract."""
import hashlib
import json
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    target = PHASE / 'implementation_pins_v4.json'
    old = json.loads((PHASE / 'implementation_pins_v3.json').read_text(encoding='utf-8'))
    entry = json.loads((PHASE / 'closure_entry.json').read_text(encoding='utf-8'))
    docs = {'HANDOFF.md', 'ROADMAP.md'} | {
        str((PHASE / n).relative_to(ROOT)).replace('\\', '/') for n in
        ('REPORT.md', 'REVIEW_PACKAGE.md', 'unresolved.md', 'OPUS_REVIEW_PROMPT.md')}
    runner = 'analysis/phase7i1-tower-combat/run_tests.py'
    mutable = docs | set(old['pins']) | set(old['added']) | {runner}
    preserved = {n: digest for n, digest in entry['hashes'].items() if n not in mutable}
    for n, digest in preserved.items():
        if sha(ROOT / n) != digest:
            raise ValueError('entry evidence changed: ' + n)
    old['version'] = 'v4'
    old['author'] = 'Codex owner-authorized final closure'
    old['supersedes_for_runner'] = 'v4 active; v1/v2/v3 manifests preserved as history'
    old['pins'] = {n: sha(ROOT / n) for n in old['pins']}
    for n, row in old['added'].items():
        row['sha256'] = sha(ROOT / n)
    name = 'server/combat_gateway/tower_reward_data.json'
    old['added'][name] = dict(sha256=sha(ROOT / name), reason='source-extracted tower reward pools')
    old['preserved'] = preserved
    old['verification'] = {n: sha(ROOT / n) for n in (
        runner, 'server/combat_gateway/tests/test_phase7i1_rewards_v1.py',
        'analysis/phase7i1-tower-combat/extract_tower_rewards.py',
        'analysis/phase7i1-tower-combat/pin_closure.py',
        'analysis/phase7i1-tower-combat/closure_entry.json')}
    with target.open('x', encoding='utf-8') as stream:
        json.dump(old, stream, indent=2)
        stream.write('\n')
    print('v4 pins created; preserved entry evidence:', len(preserved))


if __name__ == '__main__':
    main()
