"""Pin coroutine and animation-action source contracts as data."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source
from yield_branches_sol2 import derive as branches, SOURCE_SHA
from verify_buff_timer_runtime import derive as timer_source

TARGET = Path(__file__).with_suffix('.json')


def derive():
    virtual = 'both/yield_mgr.py'
    path, tier = source.view.resolve(virtual)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SOURCE_SHA
    value = source.lit.read_source_text(path)
    lines = value.splitlines()
    names = {'YieldFunction', 'RunGenerator', 'RegisterCallback', 'PopCallback', 'StopGenerator',
             'PauseGenerator', 'ReRunGenerator', 'ImmediateRunGenerator', 'ClearGeneratorTimer',
             '_YieldCallbackEvent', '_YieldTimerCallback', 'ReleaseYieldMgr', 'IsWaiting'}
    bodies = {node.name: hashlib.sha256('\n'.join(lines[node.lineno - 1:node.end_lineno]).encode()).hexdigest()
              for node in ast.walk(ast.parse(source.parsable(value)))
              if isinstance(node, ast.FunctionDef) and node.name in names}
    assert set(bodies) == names
    animation = {}
    for virtual, wanted in {
        'gcore/action/spell_action.py': ('Action_RegisterAnimEvent', 'Action_UnregisterAnimEvent', '_DefaultAnimEventCallback'),
        'gcore/components/anim_comp.py': ('animUnRegisterAnimEvent',),
        'gcore/entities/anim_control.py': ('UnregisterEvent',)}.items():
        animation[virtual] = dict(source=source.PINS.get(virtual), functions={
            name: hashlib.sha256(body.encode()).hexdigest() for name, body in functions(virtual, wanted).items()})
        animation[virtual]['source'] = source.PINS[virtual]
    return dict(classification='CONFIRMED source/bytecode mechanisms; gameplay and dedicated-server parity UNKNOWN',
                source=dict(path=path.relative_to(source.ROOT).as_posix(), tier=tier, sha256=SOURCE_SHA),
                functions=bodies, branches=branches(), timers=timer_source(), animation=animation,
                boundaries='Neutral TIME/raw-generator/handle waits and actions only; scaled unit binding and other yield modes refuse',
                ordering='Existing match timer creation order at equal deadlines is INFERRED')


if __name__ == '__main__':
    value = derive()
    if '--write' in sys.argv:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    else:
        assert json.loads(TARGET.read_text()) == value
    print('Coroutine source and action bridge verified')
