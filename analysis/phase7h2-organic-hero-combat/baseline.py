"""Read-only baseline inventory; recovered modules are never imported."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PHASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    prior = ROOT / 'analysis/phase7h1-hero-death-respawn'
    runner = load('h1_baseline', prior / 'run_tests.py')
    pins = runner.verify()
    golden = runner.golden()
    paths = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    protected = {name: sha(ROOT / name) for name in paths if name and (
        name.startswith('analysis/') or '/tests/' in name)}
    sources = {}
    for phase in ('phase7f2-organic-basic-attack', 'phase7h1-hero-death-respawn'):
        for name, row in json.loads((ROOT / 'analysis' / phase / 'source_hashes.json').read_text()).items():
            if sha(ROOT / name) != row['sha256']:
                raise ValueError('recovered source pin changed: ' + name)
            sources[name] = row
    record = dict(head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip(),
        branch=subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT).decode().strip(),
        initial_worktree_clean=True, prior_pins=pins, prior_golden=golden,
        latest_runner='analysis/phase7h1-hero-death-respawn/run_tests.py',
        accepted_test_record_sha256=sha(prior / 'tests-review-closure.json'),
        protected=protected, source_hashes=sources,
        production={name: sha(ROOT / name) for name in paths if name.startswith('server/')
                    and '/tests/' not in name},
        database_initial_running=False, database_tcp_error=10013,
        database_status_escalation_same_error=True, device_modified=False)
    path = PHASE / 'baseline.json'
    with path.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2)
        stream.write('\n')
    print(json.dumps(dict(head=record['head'], protected=len(protected),
                         sources=len(sources), pins=pins, golden=golden), indent=2))


if __name__ == '__main__':
    main()
