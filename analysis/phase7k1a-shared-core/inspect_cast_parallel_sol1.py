"""Resolve the parallel-cast decompiler defect from hash-gated bytecode data."""
import hashlib
import json
from pathlib import Path
import sys

from xdis.bytecode import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

from review_source_sol2 import functions, source

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMAGE = ROOT / 'dump/script-decoder/full-recovery/original/part6/outputs/6618fc92/normalized.pyc'
EXPECTED = '4256782c8038946f8a0be179b588babf21c67de5fd54dcaf5dc01ab9a4d5dba0'
TARGET = HERE / 'cast_lifecycle_inventory_sol1.json'
NAMES = {
    'gcore/systems/cmd_system.py': ('_ConvertChargeSpell', '_ProcCastChargeSpell',
                                  '_ProcCastParallelSpell', '_ProcSpellCommand'),
    'gcore/systems/spell_system.py': ('CheckSpellCaster', 'StartCastSpell', 'SpellEnd',
                                    '_StartSpellCharge', 'CancelPreCast', 'EndPreCast',
                                    'StartMainCast', 'PromoteParallelSpell', 'SyncParallelToCurSpell'),
}


def derive():
    assert hashlib.sha256(IMAGE.read_bytes()).hexdigest() == EXPECTED
    version, _, _, module, *_ = load_module(str(IMAGE))
    assert version[:2] == (2, 7)
    pending, found = [module], []
    while pending:
        code = pending.pop()
        pending.extend(value for value in code.co_consts if hasattr(value, 'co_code'))
        if code.co_name == '_ProcCastParallelSpell':
            found.append(code)
    assert len(found) == 1
    rows = {row.offset: row for row in Bytecode(found[0], opcode_27)}
    expected = {77: ('LOAD_ATTR', 'is_exchange_parallel'), 80: ('POP_JUMP_IF_TRUE', 98),
                92: ('LOAD_ATTR', 'NORMAL'), 95: ('JUMP_FORWARD', 110),
                107: ('LOAD_ATTR', 'SWITCH'), 110: ('STORE_FAST', 'parallel_type'),
                131: ('POP_JUMP_IF_FALSE', 165), 140: ('LOAD_ATTR', 'ExChangeCurParallel'),
                174: ('LOAD_ATTR', 'CommandCastSpell'), 250: ('POP_JUMP_IF_FALSE', 305),
                271: ('POP_JUMP_IF_FALSE', 305), 280: ('LOAD_ATTR', 'ExChangeCurParallel'),
                295: ('LOAD_ATTR', 'NONE')}
    for offset, value in expected.items():
        assert (rows[offset].opname, rows[offset].argval) == value, offset
    records = {}
    for virtual, names in NAMES.items():
        bodies = functions(virtual, names)
        records[virtual] = dict(source=source.PINS[virtual], functions={
            name: hashlib.sha256(body.encode()).hexdigest() for name, body in bodies.items()})
    return dict(classification='CONFIRMED source/bytecode dependency inventory; implementation remains open',
                image=IMAGE.relative_to(ROOT).as_posix(), image_sha256=EXPECTED,
                source_functions=records, assertions={str(key): list(value) for key, value in expected.items()},
                corrected_branch='SWITCH if spell.is_exchange_parallel else NORMAL',
                failure_restore='After a failed SWITCH cast, exchange back to NONE',
                implementation_started=False, live_enabled=False,
                open_dependencies=['charge input/status/timers/cancel refunds', 'parallel spell/animation ownership',
                                   'immune template lifetime', 'default module dispatch',
                                   'native speed/target geometry where source invokes them'])


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Parallel cast branch verified; lifecycle implementation remains open')
