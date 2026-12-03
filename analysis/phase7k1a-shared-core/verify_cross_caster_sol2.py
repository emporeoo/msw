"""Verify cross-caster replacement branches against pinned Python2 bytecode."""
import hashlib
import json
from pathlib import Path
import sys

from xdis.bytecode import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27
from verify_buff_timer_branches import IMAGE, EXPECTED, ROOT

TARGET = Path(__file__).with_name('cross_caster_branches_sol2_v2.json')


def derive():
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
    expected = {817: ('POP_JUMP_IF_FALSE', 991), 823: ('POP_JUMP_IF_FALSE', 991),
                838: ('COMPARE_OP', 'is-not'), 841: ('POP_JUMP_IF_FALSE', 991),
                865: ('COMPARE_OP', '=='), 868: ('POP_JUMP_IF_FALSE', 887),
                880: ('INPLACE_ADD', None), 969: ('LOAD_ATTR', 'DelBuffFromUnit'),
                982: ('LOAD_CONST', None), 985: ('STORE_FAST', 'buff'),
                994: ('STORE_FAST', 'inherit_duration_list'),
                1000: ('STORE_FAST', 'inherit_duration'),
                1006: ('POP_JUMP_IF_FALSE', 1331),
                1177: ('LOAD_ATTR', 'ModifyBuffAmount'), 1221: ('RETURN_VALUE', None),
                1231: ('LOAD_CONST', 'is_reset_timer'), 1240: ('POP_JUMP_IF_FALSE', 1306),
                1309: ('LOAD_ATTR', 'DelBuffFromUnit'), 1325: ('STORE_FAST', 'buff'),
                1340: ('LOAD_ATTR', 'CreateBuffObject')}
    for offset, value in expected.items():
        assert (rows[offset].opname, rows[offset].argval) == value, offset
    return dict(classification='CONFIRMED bytecode branch proof; no recovered execution',
                image=IMAGE.relative_to(ROOT).as_posix(), image_sha256=EXPECTED,
                assertions={str(offset): list(value) for offset, value in expected.items()},
                conclusion='Different caster deletes first; same ID alone carries amount; non-reset single stacks replace; multi-stacks return before reset flag')


if __name__ == '__main__':
    value = derive()
    if '--write' in sys.argv:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    else:
        assert json.loads(TARGET.read_text()) == value
    print('Cross-caster replacement bytecode verified')
