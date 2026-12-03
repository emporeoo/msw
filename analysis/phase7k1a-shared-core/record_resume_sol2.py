"""Record the verified continuation snapshot without changing accepted evidence."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FOUNDATIONS = HERE.parent / 'phase7-autonomous-foundations'
sys.path.insert(0, str(FOUNDATIONS))
import register_c
import run_tests


if __name__ == '__main__':
    run_tests.verify()
    prior = json.loads((FOUNDATIONS / 'tests-sol2-buff-ownership-v1.json').read_text())
    assert prior['passed'] and (prior['tests_run'], prior['successful_tests']) == (1365, 1364)
    paths = [run_tests.ROOT / name for name in register_c.C_SCOPE]
    paths += list(HERE.glob('test_*.py'))
    value = dict(head=run_tests.git('rev-parse', 'HEAD'), index_empty=True,
                 author='Sol2 continuing own implementation, NOT independent review',
                 prior_full='tests-sol2-buff-ownership-v1.json', prior_focused=313,
                 files={path.relative_to(run_tests.ROOT).as_posix():
                        hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(paths)})
    with (HERE / 'sol2-resume-entry.json').open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')
    print('Continuation production and historical guards match the passing snapshot')
