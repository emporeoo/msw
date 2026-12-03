"""Pin the timer manager source needed to interpret retained per-stack timer objects."""
import ast
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'phase7k0-kit-contract'))
import source

EXPECTED = '4fbc6ece133f770f143c67920232ec1dd9f92d4791fc7f7e3655e0d3df20d096'
TARGET = HERE / 'buff_timer_runtime.json'


def derive():
    path, tier = source.view.resolve('both/timer_mgr.py')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == EXPECTED, 'timer source drift'
    text = source.lit.read_source_text(path)
    lines, functions = text.splitlines(keepends=True), {}
    for node in ast.walk(ast.parse(source.parsable(text))):
        if isinstance(node, ast.FunctionDef) and node.name in ('Release', 'NewTimer', 'Reset', 'UpdateFrame_TimerMgr'):
            assert node.name not in functions
            if node.name == 'Release':
                attributes = {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)
                              and isinstance(n.ctx, ast.Store)}
                assert attributes == {'callback_func', 'callback_args', 'callback_kwargs'}
            functions[node.name] = dict(line=node.lineno, sha256=hashlib.sha256(
                ''.join(lines[node.lineno - 1:node.end_lineno]).encode('utf-8')).hexdigest())
    assert len(functions) == 4
    return dict(classification='CONFIRMED recovered source interpretation; no recovered execution',
                source=dict(virtual='both/timer_mgr.py', path=path.relative_to(ROOT).as_posix(),
                            tier=tier, sha256=EXPECTED), functions=functions,
                new_timer='int(duration), minimum one millisecond',
                reset='preserves timer GUID; int(duration) without minimum; nonfuture expiry not inserted',
                expired_metadata='Release clears callbacks only; expire and GUID remain readable',
                limitation='Equal-deadline callback order remains the existing creation-order inference')


if __name__ == '__main__':
    result = derive()
    if '--write' in sys.argv:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(result, indent=2) + '\n')
    else:
        assert json.loads(TARGET.read_text()) == result
    print('Pinned buff timer runtime source verified')
