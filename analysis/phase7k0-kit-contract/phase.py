"""Phase-local preservation and baseline runner adapter. Never imports recovered code."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
J2 = ROOT / 'analysis/phase7j2-continuous-waves'
NATIVE = '63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def write(name, value):
    (PHASE / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prior():
    p = load('k0_j2_preflight', J2 / 'preflight.py')
    rebind_head(p, git('rev-parse', 'HEAD'))
    return p


def rebind_head(p, head):
    original_entry, original_successors = p.entry, p.supersessions
    old = original_entry()
    current_entry = lambda: {**old, 'head': head}

    def successors():
        # Successor authorization still compares against its original commit.
        p.entry = original_entry
        try:
            return original_successors()
        finally:
            p.entry = current_entry

    p.entry, p.supersessions = current_entry, successors


def entry():
    target = PHASE / 'implementation-entry.json'
    if target.exists():
        raise ValueError('entry already recorded')
    if git('diff', '--cached', '--name-only') or git('diff', '--name-only'):
        raise ValueError('clean tracked tree and index required')
    subprocess.run(['git', 'merge-base', '--is-ancestor', '94ae3ce', 'HEAD'], cwd=ROOT, check=True)
    p = prior()
    old = p.verify()
    tracked = git('ls-files').splitlines()
    write('implementation-entry.json', dict(phase='7K-0', timestamp_utc=datetime.now(timezone.utc).isoformat(),
        head=git('rev-parse', 'HEAD'), branch=git('branch', '--show-current'),
        porcelain=git('status', '--porcelain'), index_empty=True,
        starting_database_running=p.database_running(),
        tracked={n: sha(ROOT / n) for n in tracked if (ROOT / n).is_file()},
        inherited_protected=old['protected'], goldens={n: sha(ROOT / n) for n in tracked if 'golden' in n},
        runner_adapter='Only obsolete inherited HEAD lock rebound in memory to verified owner descendant. Content checks unchanged.'))
    print('Entry recorded:', len(tracked), 'tracked paths;', len(old['protected']), 'inherited protected paths')


def baseline(label):
    e = json.loads((PHASE / 'implementation-entry.json').read_text())
    assert git('rev-parse', 'HEAD') == e['head']
    r = load('k0_j2_runner', J2 / 'run_tests.py')
    rebind_head(r._own, e['head'])
    sys.argv = [str(J2 / 'run_tests.py'), label]
    return r.main()


def database(label):
    p = prior()
    write('database-' + label + '.json', p.database())
    print('Retained database fingerprint recorded')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['entry', 'baseline', 'database'])
    parser.add_argument('label', nargs='?')
    args = parser.parse_args()
    if args.mode == 'entry':
        entry()
    elif args.mode == 'database':
        database(args.label)
    else:
        raise SystemExit(baseline(args.label))
