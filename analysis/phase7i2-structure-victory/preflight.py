"""Record the committed entry baseline without changing historical evidence."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode().strip()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def main():
    target = PHASE / 'entry.json'
    if target.exists():
        raise ValueError('entry record already exists')
    prior = ROOT / 'analysis/phase7i1-tower-combat'
    runner = module('i1_preflight', prior / 'run_tests.py')
    runner.verify_history()
    runner.implementation_pins()
    replacements = runner.approved_replacements()
    names = git('ls-files', '-z').split('\0')
    hashes = {name: sha(ROOT / name) for name in names if name and (ROOT / name).is_file()}
    protected = {name: digest for name, digest in hashes.items()
                 if name.startswith('analysis/') or '/tests/' in name}
    record = dict(phase='7I-2', baseline_head=git('rev-parse', 'HEAD'),
        branch=git('branch', '--show-current'),
        index_diff=git('diff', '--cached', '--name-only'),
        tracked_diff=git('diff', '--name-only'),
        status=git('status', '--porcelain=v2', '--untracked-files=all'),
        gitlinks=[name for name in names if name and (ROOT / name).is_dir()],
        owner_acceptance='Explicit confirmation in this chat: accept 7I-1 at 3b47b2a and proceed with 7I-2.',
        baseline_record_sha256=sha(prior / 'tests-opus-closure-review-1.json'),
        active_prior_pins_sha256=sha(prior / 'implementation_pins_v5.json'),
        approved_replacements=replacements, protected=protected, tracked_hashes=hashes)
    target.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(head=record['baseline_head'], protected=len(protected),
                         prior_pins_verified=True, approved_replacements=len(replacements))))


if __name__ == '__main__':
    main()
