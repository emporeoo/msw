"""Create versioned implementation pins without changing historical manifests."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from baseline import ROOT, PHASE, sha

ALLOWED = frozenset('server/combat_gateway/' + name for name in (
    'attack_input.py', 'basic_attack.py', 'combat_damage.py', 'match_runtime.py',
    'gameplay_start.py', 'hero_lifecycle.py', 'README.md'))
REASONS = dict(attack_input='resolve original target GUID against real heroes under the match lock',
    basic_attack='hero targeting, source range snapshots, existing-lane chase and ARM64 secondary selection',
    combat_damage='physical hero victims, source assist/repeat settlement, combat statistics and human lifecycle',
    match_runtime='run combat-status expiration in the existing reserved 500_2 phase',
    gameplay_start='reject dead movement while retaining ordinary ping responses',
    hero_lifecycle='source arithmetic for the expanded hero combat path',
    README='document supported hero combat, evidence limits and the active phase runner')


def verify_history():
    baseline = json.loads((PHASE / 'baseline.json').read_text())
    for name, expected in baseline['protected'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('protected historical bytes changed: ' + name)
    freeze = json.loads((PHASE / 'scope_freeze.json').read_text())
    for name, expected in freeze['files'].items():
        if sha(PHASE / name) != expected:
            raise ValueError('scope freeze changed: ' + name)
    for name, row in baseline['source_hashes'].items():
        if sha(ROOT / name) != row['sha256']:
            raise ValueError('recovered source changed: ' + name)
    sources = json.loads((PHASE / 'source_hashes.json').read_text())
    for name, row in sources.items():
        if sha(ROOT / name) != row['sha256']:
            raise ValueError('7H-2 source changed: ' + name)
    return baseline


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('version', type=int)
    args = cli.parse_args()
    baseline = verify_history()
    entries = {}
    for name, expected in baseline['production'].items():
        actual = sha(ROOT / name)
        if actual != expected:
            if name not in ALLOWED:
                raise ValueError('unscoped production mutation: ' + name)
            entries[name] = dict(original_sha256=expected, current_sha256=actual,
                                 reason=REASONS[Path(name).stem])
    name = 'server/combat_gateway/hero_combat_data.json'
    entries[name] = dict(original_sha256=None, current_sha256=sha(ROOT / name),
        reason='new literal-extracted hero model radii and full source combat event list')
    paths = [p for p in PHASE.rglob('*') if p.is_file() and 'private' not in p.parts
             and '__pycache__' not in p.parts and (p.suffix in ('.py', '.java')
                or p.suffix == '.json' and not p.name.startswith(('implementation_pins_', 'tests-')))]
    paths += [ROOT / name for name in entries]
    paths += [ROOT / 'server/combat_gateway/hero_combat_data.json',
              ROOT / 'server/combat_gateway/tests/test_phase7h2_hero_combat.py',
              PHASE / 'combat_data.json']
    record = dict(phase='7H-2', version=args.version,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        baseline_sha256=sha(PHASE / 'baseline.json'),
        frozen_scope_sha256=sha(PHASE / 'scope_freeze.json'),
        preserved_paths=len(baseline['protected']), entries=entries,
        pins={str(path.relative_to(ROOT)).replace('\\', '/'): sha(path) for path in sorted(set(paths))})
    with (PHASE / ('implementation_pins_v%d.json' % args.version)).open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
    print(json.dumps(dict(version=args.version, changed=sorted(entries), pinned=len(record['pins']))))


if __name__ == '__main__':
    main()
