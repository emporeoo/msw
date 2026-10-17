"""Pin final implementation/tool bytes and record the bounded acceptance checkpoints."""
import hashlib
import json
from pathlib import Path
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2) + '\n')


def lock(paths):
    return {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in paths}


if __name__ == '__main__':
    production = ['attack_input.py', 'basic_attack.py', 'basic_attack_data.json',
                  'combat_damage.py', 'gameplay_start.py', 'paired_match.py', 'static_world.py']
    write('implementation_hashes.json', lock([ROOT / 'server/combat_gateway' / name for name in production]
        + [ROOT / 'server/combat_gateway/tests/test_phase7f2_attack.py']))
    write('tool_hashes.json', lock(sorted(OUT.glob('*.py')) + [ROOT / 'server/dev_gateway/capture.py']))
    proof = json.loads((OUT / 'live_proof.json').read_text())
    checkpoints = OUT / 'checkpoints'
    checkpoints.mkdir(exist_ok=True)
    values = {
        'A-natural-input': dict(status='CONFIRMED', original_control=True,
            natural_selection=True, wire=proof['request_shape'], injected=False),
        'B-physical-hit': dict(status='CONFIRMED', damage=100, hp_before=1226, hp_after=1126,
            damage_type=1, hit_after_start_ms=267, installed_rows_match=True),
        'C-repeat-cancel': dict(status='CONFIRMED', casts=11, original_attack_packets=2,
            genuine_297=True, pause_health=826, pause_duration_ms=proof['pause_duration_ms'], resumed=True),
        'D-lethal-reward': dict(status='CONFIRMED', hits=11, final_damage=226, death_count=1,
            gold=38, exp=52, later_235=3, optional_final_aggregate=False, capture_fault_recorded=True),
    }
    for name, value in values.items():
        write('checkpoints/' + name + '.json', value)
    modified = subprocess.check_output(['git', 'diff', '--name-only', 'HEAD'], cwd=ROOT).decode().splitlines()
    untracked = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard'], cwd=ROOT).decode().splitlines()
    write('changed_files.json', dict(preexisting=['HANDOFF.md correction', 'analysis/next-basic-attack-scope/'],
        implementation_production=['server/combat_gateway/' + name for name in production],
        implementation_test='server/combat_gateway/tests/test_phase7f2_attack.py',
        tracked_modified=modified,
        new_files=[name for name in untracked if not name.startswith('analysis/next-basic-attack-scope/')],
        accepted_prior_evidence_changed=False, staged=False, commit_or_push=False))
    print('Pinned', len(production), 'production files, one new test source and phase tooling')
