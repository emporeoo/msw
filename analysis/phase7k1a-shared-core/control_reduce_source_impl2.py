"""Pin control-duration arithmetic and attribute retiming without recovered execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from review_source_sol2 import functions, source
from extract_core_data import EXTRA_SOURCES
from verify_buff_timer_runtime import derive as timer_source

TARGET = Path(__file__).with_name('control_reduce_source_impl2_v2.json')


def derive():
    records = {}
    for virtual, names in {
        'gcore/systems/buff_system.py': ('_CheckControlReduce', 'ResetBuffDuration', 'ModifyEffectDuration'),
        'gcore/action/buff_action.py': ('Action_ResetBuffDuration',),
        'gcore/entities/buff.py': ('IsControlBuff',),
    }.items():
        records[virtual] = dict(functions={name: hashlib.sha256(body.encode()).hexdigest()
            for name, body in functions(virtual, names).items()}, source=source.PINS[virtual])
    buff_text = source.text('gcore/entities/buff.py')
    buff_lines = buff_text.splitlines()
    buff_tree = ast.parse(source.parsable(buff_text))
    buff_class = next(node for node in buff_tree.body if isinstance(node, ast.ClassDef) and node.name == 'Buff')
    constructor = next(node for node in buff_class.body if isinstance(node, ast.FunctionDef) and node.name == '__init__')
    constructor_body = '\n'.join(buff_lines[constructor.lineno-1:constructor.end_lineno])
    assert 'self.max_duration_origin = self.max_duration' in constructor_body
    records['gcore/entities/buff.py']['functions']['Buff.__init__'] = hashlib.sha256(constructor_body.encode()).hexdigest()
    virtual = 'gcore/events/attr_trigger.py'
    path, tier = source.view.resolve(virtual)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == EXTRA_SOURCES[virtual]
    text = source.lit.read_source_text(path)
    lines = text.splitlines()
    node = next(node for node in ast.walk(ast.parse(source.parsable(text)))
                if isinstance(node, ast.FunctionDef) and node.name == '_ModUnitAttr_ControlReduce')
    body = '\n'.join(lines[node.lineno-1:node.end_lineno])
    assert 'if old_val == 0:' in body and 'factor = new_val / old_val' in body
    assert 'buff.max_duration *= factor' in body and 'Action_ResetBuffDuration(buff, new_left_time)' in body
    records[virtual] = dict(path=path.relative_to(source.ROOT).as_posix(), tier=tier,
        sha256=EXTRA_SOURCES[virtual], function_sha256=hashlib.sha256(body.encode()).hexdigest())
    return dict(classification='CONFIRMED source control duration/retiming; neutral-clock bounded implementation',
        sources=records, timer_runtime=timer_source(),
        rules=dict(initial='Scale nonzero left/proto durations, minimum1; skip friendly source spells or explicit ignore',
            retime='Skip old0/ignored/noncontrol/nonpositive remaining; scale remaining by new/old',
            maximum='ResetBuffDuration restores max_duration_origin after the temporary scale',
            expiry='int(duration), minimum1; nonpositive Action_ResetBuffDuration deletes',
            effect='Publish ON_MODIFY_EFFECT_DURATION and NotifyModifyEffectDuration for active longest effect'))


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Source control-duration arithmetic and timer reset verified')
