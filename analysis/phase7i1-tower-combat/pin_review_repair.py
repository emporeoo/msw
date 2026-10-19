"""Create the Phase 7I-1 review-repair pin manifest (``implementation_pins_v3.json``).

The delivered v1/v2 manifests omitted ``paired_match.py`` and ``static_world.py`` (review
finding F15). This manifest pins every production file the phase changes or adds, including
the review's ``attack_input.py`` wiring, with the before-digest taken from the frozen
``production_before`` when present and otherwise from the ``HEAD`` blob. It never edits
v1/v2 and refuses to overwrite itself.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
TARGET = PHASE / 'implementation_pins_v3.json'

CHANGED = {
    'server/combat_gateway/basic_attack.py':
        'route a tower victim to the tower module for attack eligibility',
    'server/combat_gateway/building_entities.py':
        'expose the pinned template/HP and accept the real tower-spell ownership hook',
    'server/combat_gateway/combat_damage.py':
        'tower damage entry, tower-victim hits, hate hook and the source tower-kill record',
    'server/combat_gateway/static_world.py':
        'bind tower combat where the match combat state is created',
    'server/combat_gateway/paired_match.py':
        'bind the same tower combat in the bounded paired match',
    'server/combat_gateway/attack_input.py':
        'resolve an enemy tower GUID as a basic-attack target (review repair F1)',
}
ADDED = {
    'server/combat_gateway/tower_combat.py':
        'match-owned tower startup, targeting, firing, damage, reception and destruction',
    'server/combat_gateway/tower_data.json':
        'restricted-literal extraction of tower templates, attack protos, buffs and defaults',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def head_shas(name):
    """Digests of the ``HEAD`` blob in its LF form and its CRLF (``core.autocrlf``) form."""
    blob = subprocess.run(['git', 'show', 'HEAD:' + name], cwd=ROOT, check=True,
                          capture_output=True).stdout
    return (hashlib.sha256(blob).hexdigest(),
            hashlib.sha256(blob.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')).hexdigest())


def main():
    if TARGET.exists():
        raise SystemExit('pin manifest already exists: ' + TARGET.name)
    freeze = json.loads((PHASE / 'scope_freeze.json').read_text())
    before = freeze['production_before']
    pins, origin = {}, {}
    for name in sorted(CHANGED):
        heads = head_shas(name)
        original = before.get(name) or heads[0]
        if original not in heads:
            raise SystemExit('freeze and HEAD disagree for ' + name)
        current = sha(ROOT / name)
        if current == original:
            raise SystemExit('expected a change in ' + name)
        pins[name] = current
        origin[name] = original
    unchanged = [name for name in sorted(before) if name not in CHANGED
                 and sha(ROOT / name) == before[name]]
    if set(unchanged) | {n for n in before if n in CHANGED} != set(before):
        raise SystemExit('an unscoped frozen production file changed')
    record = dict(phase='7I-1', version='v3', author='independent review repair',
                  scope_freeze_sha256=sha(PHASE / 'scope_freeze.json'),
                  scoping_sha256=freeze['scoping_sha256'],
                  supersedes_for_runner='implementation_pins.json (v1/v2 kept unmodified)',
                  pins=pins,
                  added={name: dict(sha256=sha(ROOT / name), reason=reason)
                         for name, reason in sorted(ADDED.items())},
                  unchanged=unchanged, changed_from_head=origin,
                  reasons=dict(sorted({**CHANGED, **ADDED}.items())))
    TARGET.write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(pins=len(pins), added=len(ADDED), unchanged=len(unchanged)), indent=2))


if __name__ == '__main__':
    main()
