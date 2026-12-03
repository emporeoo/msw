"""Seal the incoming Sol2 snapshot before DeepSeek edits anything (independent-review entry)."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PHASES = ('phase7k0b-native-contracts', 'phase7j3-tower-scaling',
          'phase7k1a-shared-core', 'phase7k2-roster-shell')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    files = list((ROOT / 'server').rglob('*.py')) + list((ROOT / 'server').rglob('*.json'))
    for phase in PHASES:
        folder = ROOT / 'analysis' / phase
        files.extend(p for p in folder.rglob('*') if p.is_file()
                     and not set(p.relative_to(folder).parts) & {'private', '__pycache__'})
    files.extend(p for p in HERE.glob('*') if p.is_file()
                 and not p.name.startswith(('secret_audit', 'package_manifest'))
                 and p.name not in ('entry.json',))
    files = sorted(set(files))
    prior = json.loads((HERE / 'tests-sol2-roster-actor-world-v1.json').read_text())
    assert prior['passed'] and (prior['tests_run'], prior['successful_tests']) == (1552, 1551)
    value = dict(
        author='DeepSeek incoming-snapshot seal; Sol2-authored tree, NOT self-reviewed',
        head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        empty_index=not subprocess.check_output(['git', 'diff', '--cached', '--name-only'],
                                                cwd=ROOT, text=True).strip(),
        prior_full='tests-sol2-roster-actor-world-v1.json',
        prior_counts=[prior['tests_run'], prior['successful_tests']],
        prior_expected_failures=prior['expected_failures'],
        prior_kit_tests=prior['kit_core_tests'], prior_roster_tests=prior['roster_shell_tests'],
        unreviewed_since='analysis/phase7k1a-shared-core/sol2-sol1-review-entry-v2.json',
        files={p.relative_to(ROOT).as_posix(): sha(p) for p in files})
    assert value['empty_index']
    with (HERE / 'deepseek-incoming-entry-v1.json').open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')
    print('Sealed incoming Sol2 snapshot:', len(value['files']), 'files')


if __name__ == '__main__':
    main()
