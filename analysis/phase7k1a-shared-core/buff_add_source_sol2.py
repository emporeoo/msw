"""Pin post-add source callbacks and refresh/release branches without execution."""
import hashlib
import json
from pathlib import Path
import sys

from xdis.bytecode import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27
from review_source_sol2 import functions, source
from verify_buff_timer_branches import IMAGE, EXPECTED, ROOT

TARGET = Path(__file__).with_name('buff_add_source_sol2_v2.json')


def derive():
    virtual = 'gcore/systems/buff_system.py'
    bodies = functions(virtual, ('AddBuffFromProto', '_OnAddedBuff'))
    event_bodies = functions('gcore/components/event_comp.py', ('eventPublish',))
    assert hashlib.sha256(IMAGE.read_bytes()).hexdigest() == EXPECTED
    version, _, _, module, *_ = load_module(str(IMAGE))
    assert version[:2] == (2, 7)
    pending, found = [module], []
    while pending:
        code = pending.pop()
        pending.extend(value for value in code.co_consts if hasattr(value, 'co_code'))
        if code.co_name == 'AddBuffFromProto':
            found.append(code)
    assert len(found) == 1
    rows = {row.offset: row for row in Bytecode(found[0], opcode_27)}
    expected = {1202: ('LOAD_ATTR', '_OnAddedBuff'), 1218: ('LOAD_FAST', 'buff'),
                1221: ('RETURN_VALUE', None), 1286: ('LOAD_ATTR', '_OnAddedBuff'),
                1302: ('LOAD_FAST', 'buff'), 1305: ('RETURN_VALUE', None),
                1850: ('JUMP_IF_FALSE_OR_POP', 1895), 1871: ('LOAD_ATTR', 'ON_ADD_BUFF'),
                1874: ('LOAD_CONST', 'event_spell'), 1880: ('LOAD_CONST', 'event_buff_id'),
                1886: ('LOAD_CONST', 'event_target'), 1899: ('LOAD_ATTR', 'is_released'),
                1902: ('POP_JUMP_IF_FALSE', 1909), 1908: ('RETURN_VALUE', None),
                2492: ('LOAD_ATTR', '_OnAddedBuff'), 2508: ('LOAD_FAST', 'buff'),
                2511: ('RETURN_VALUE', None)}
    for offset, value in expected.items():
        assert (rows[offset].opname, rows[offset].argval) == value, offset
    return dict(classification='CONFIRMED source/bytecode post-add branches, no native/live proof',
                source=source.PINS[virtual], functions={name: hashlib.sha256(body.encode()).hexdigest()
                                                       for name, body in bodies.items()},
                event_dispatch=dict(source=source.PINS['gcore/components/event_comp.py'], functions={
                    name: hashlib.sha256(body.encode()).hexdigest() for name, body in event_bodies.items()}),
                image=IMAGE.relative_to(ROOT).as_posix(), image_sha256=EXPECTED,
                assertions={str(offset): list(value) for offset, value in expected.items()},
                conclusion='New/replaced instances notify then caster ON_ADD_BUFF, release check, target ON_ADDED_BUFF; refresh/amount branches publish target only and return original buff',
                boundary='Supported non-debuff timed buffs only; pre-add/duration/proxy hooks remain gated; post-add subscriber errors log and continue per eventPublish')


if __name__ == '__main__':
    value = derive()
    if '--write' in sys.argv:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    else:
        assert json.loads(TARGET.read_text()) == value
    print('Post-add callback source branches verified')
