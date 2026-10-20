"""Create a fresh scoped manifest; historical manifests are never rewritten."""
import json
from pathlib import Path
import sys
import preflight

PHASE = Path(__file__).resolve().parent


def main():
    version = int(sys.argv[1])
    target = PHASE / ('implementation_pins_v%d.json' % version)
    if target.exists():
        raise ValueError('fresh pin version required')
    entry = preflight.entry()
    reasons = {
        'ai_movement.py': 'Generalize only registered wave movers, measured mid-lane corners, chase and faction AOI; preserve fixture replay.',
        'basic_attack.py': 'Accept visible registered enemy soldiers and chase moving wave targets through existing hero attack control.',
        'building_entities.py': 'Accept exact registered hostile soldier identities in building destruction lifecycle.',
        'combat_damage.py': 'Wave construction, ordered phases, physical damage, DirectKill, shared rewards and non-hero hero-kill attribution.',
        'match_runtime.py': 'Explicit construction switch and wave subsystem teardown on runtime close.',
        'paired_match.py': 'Pass the explicit wave switch into the single shared match constructor.',
        'server.py': 'Default-off --waves operator flag and phase-local private output path.',
        'static_world.py': 'Pass the operator wave switch to ordinary and shared production match construction.',
        'tower_combat.py': 'Soldier enemy sets, source priorities/damage/defence toggles and soldier-caused destruction.',
        'README.md': 'Document the new default-off operational switch and evidence bounds.'}
    rows = {}
    for name, digest in entry['production'].items():
        current = preflight.sha(preflight.ROOT / name)
        if current != digest:
            if '/tests/' in name:
                raise ValueError('accepted test changed: ' + name)
            rows[name] = dict(original_sha256=digest, resulting_sha256=current,
                reason=reasons.get(Path(name).name) or 'Scoped source-backed first-wave integration.')
    paths = list(PHASE.rglob('*'))
    paths += list((preflight.ROOT / 'server/combat_gateway').glob('wave*'))
    paths += list((preflight.ROOT / 'server/combat_gateway').glob('soldier*'))
    pins = {name: row['resulting_sha256'] for name, row in rows.items()}
    for path in paths:
        if (path.is_file() and 'private' not in path.parts and '__pycache__' not in path.parts
                and path.suffix in ('.py', '.json', '.md')
                and not path.name.startswith('implementation_pins_')
                and not path.name.startswith('tests-')):
            pins[path.relative_to(preflight.ROOT).as_posix()] = preflight.sha(path)
    target.write_text(json.dumps(dict(phase='7J-1', version=version,
        authorization='SOL_IMPLEMENTATION_HANDOFF.md', superseded=rows, pins=pins), indent=2) + '\n')
    print('pins', version, len(pins), 'successors', len(rows))


if __name__ == '__main__':
    main()
