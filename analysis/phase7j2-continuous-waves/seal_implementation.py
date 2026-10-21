"""Write a fresh scoped implementation manifest; never replace an earlier version."""
import argparse
import json
from pathlib import Path
import hashlib
import subprocess

import preflight

PHASE, ROOT = preflight.PHASE, preflight.ROOT
REASONS = {
    'basic_attack.py': 'Validate scaled and special soldier radius/armour from the continuous source rows.',
    'building_entities.py': 'Preserve the structure callback, then fan out death to the super-minion subscriber.',
    'combat_damage.py': 'Opt-in wave schedule, one-frame passives, make-damage ratio, absolute event drains and continuous cleanup.',
    'gameplay_start.py': 'Start newly registered consumers at the retained absolute journal base.',
    'match_economy.py': 'Reuse the existing combined 261 flush for living soldier speed and permanent attribute mods.',
    'match_runtime.py': ('Opt-in schedule construction and absolute consumer-aware journal compaction; '
                         'Opus review: no compaction until every human lane has bound, so a late peer replays from 0.'),
    'paired_match.py': 'Propagate the continuous opt-in to the single shared combat owner.',
    'server.py': 'Expose --wave-schedule continuous only with --waves and accept phase-local private output.',
    'soldier_combat.py': 'Use all source soldier spell/animation rows and derive ranged attacks from missile metadata.',
    'static_world.py': 'Propagate the selected schedule through single and paired construction.',
    'tower_combat.py': 'Attach the continuous super-minion subscriber without replacing structure protection.',
    'wave_rewards.py': 'Validate levels 0-50 and settle per-level rewards, including siege and super soldiers.',
    'wave_spawn.py': 'Reuse accepted queues with level-aware creation, source mods, 472, speed and passive initialization.',
}


AUTHORIZATION = 'Owner request naming Sol and PHASE7J2_DEEPSEEK_IMPLEMENTATION_HANDOFF.md'


def seal(version, authorization=AUTHORIZATION):
    target = PHASE / ('implementation_pins_v%d.json' % version)
    if target.exists():
        raise ValueError('fresh implementation manifest version required')
    baseline = preflight.entry()
    successors = {}
    for name, original in baseline['production'].items():
        resulting = preflight.sha(ROOT / name)
        if original == resulting:
            continue
        reason = REASONS[Path(name).name]
        successors[name] = dict(original_sha256=original, resulting_sha256=resulting, reason=reason)
    added = [ROOT / 'server/combat_gateway/wave_schedule.py',
             ROOT / 'server/combat_gateway/wave_schedule_data.json']
    added += [path for path in PHASE.rglob('*.py') if 'private' not in path.parts]
    added += [PHASE / 'wave2_research_tables.json', PHASE / 'source_hashes.json',
              PHASE / 'implementation-entry.json']
    # First-wave successors written during 7J-2 (v3 onward); each equals accepted v2.
    for golden in sorted((ROOT / 'analysis/phase7j1-first-wave').glob('golden_wave_v*.json')):
        if not golden.stem.endswith('_replay') and int(golden.stem.rsplit('v', 1)[1]) >= 3:
            added += [golden, golden.with_name(golden.stem + '_replay.json')]
    added += list(PHASE.glob('golden_continuous_v*.json'))
    record = dict(phase='7J-2', version=version,
        authorization=authorization,
        baseline_head=baseline['head'], superseded=successors,
        pins={path.relative_to(ROOT).as_posix(): preflight.sha(path) for path in sorted(set(added))})
    name = 'server/combat_gateway/README.md'
    original = subprocess.check_output(['git', 'show', baseline['head'] + ':' + name], cwd=ROOT)
    record['operational_documentation'] = {name: dict(
        original_sha256=hashlib.sha256(original).hexdigest(), resulting_sha256=preflight.sha(ROOT / name),
        reason='Document the authorized continuous schedule switch and its operational bounds.')}
    target.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('version', type=int)
    parser.add_argument('--authorization', default=AUTHORIZATION)
    args = parser.parse_args()
    print(seal(args.version, args.authorization).relative_to(ROOT))
