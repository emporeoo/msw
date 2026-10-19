"""Create the Phase 7I-1 implementation pin manifest.

Records the exact after-digest of every production file this phase changes or adds, with a
stated reason, next to the frozen before-digest. Versioned: a later repair pass writes a new
file rather than editing this one.
"""
import json
import sys
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(PHASE))

import freeze_scope  # noqa: E402  (sha helper)
from freeze_scope import sha  # noqa: E402

REASONS = {
    'server/combat_gateway/tower_combat.py':
        'new match-owned tower startup, targeting, firing, damage and destruction',
    'server/combat_gateway/tower_data.json':
        'new restricted-literal extraction of the pinned tower templates and attack protos',
    'server/combat_gateway/building_entities.py':
        'expose the pinned template/HP and accept the real tower-spell ownership hook',
    'server/combat_gateway/combat_damage.py':
        'bounded tower damage entry points sharing the accepted HP/death/reborn path',
    'server/combat_gateway/basic_attack.py':
        'expose the source melee reach for the tower target check',
    'server/combat_gateway/static_world.py':
        'bind tower combat where the match combat state is created',
    'server/combat_gateway/paired_match.py':
        'bind the same tower combat in the bounded paired match',
    'server/combat_gateway/README.md':
        'document supported tower combat, evidence tiers and the active phase runner',
}

ADDED = ('server/combat_gateway/tower_combat.py', 'server/combat_gateway/tower_data.json')


def main():
    version = sys.argv[1] if len(sys.argv) > 1 else 'v1'
    target = PHASE / ('implementation_pins_%s.json' % version)
    if target.exists():
        raise SystemExit('pin manifest already exists: ' + target.name)
    freeze = json.loads((PHASE / 'scope_freeze.json').read_text())
    before = freeze['production_before']
    pins, added, unchanged = {}, {}, []
    for name, original in sorted(before.items()):
        current = sha(ROOT / name)
        if current == original:
            unchanged.append(name)
            continue
        if name not in REASONS:
            raise SystemExit('unscoped production mutation: ' + name)
        pins[name] = current
    for name in ADDED:
        added[name] = dict(sha256=sha(ROOT / name), reason=REASONS[name])
    record = dict(phase='7I-1', version=version,
                  scope_freeze_sha256=sha(PHASE / 'scope_freeze.json'),
                  scoping_sha256=freeze['scoping_sha256'],
                  pins=pins, added=added, unchanged=unchanged,
                  changed_from_freeze_before={name: before[name] for name in pins},
                  reasons={name: REASONS[name] for name in list(pins) + list(added)})
    target.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(version=version, pins=len(pins), added=len(added),
                          unchanged=len(unchanged)), indent=2))


if __name__ == '__main__':
    main()
