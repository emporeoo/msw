"""Resolve shield distance-check teardown from pinned bytecode, without execution."""
import hashlib
import json
from pathlib import Path
import sys

from xdis.bytecode import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27
from inspect_throw_bytecode_sol2 import IMAGE, EXPECTED, ROOT
from review_source_sol2 import functions, source

TARGET = Path(__file__).with_name('throw_distance_sol1_v2.json')


def derive():
    assert hashlib.sha256(IMAGE.read_bytes()).hexdigest() == EXPECTED
    version, _, _, module, *_ = load_module(str(IMAGE))
    assert version[:2] == (2, 7)
    codes = [code for code in module.co_consts if hasattr(code, 'co_code')
             and code.co_name == 'DistanceCheckAndBack']
    assert len(codes) == 1
    instructions = list(Bytecode(codes[0], opcode_27))
    rows = {row.offset: row for row in instructions}
    expected = {0: ('SETUP_LOOP', 108), 9: ('LOAD_CONST', 100),
                12: ('YIELD_VALUE', None), 48: ('COMPARE_OP', '<'),
                51: ('POP_JUMP_IF_FALSE', 60), 54: ('JUMP_ABSOLUTE', 3),
                60: ('LOAD_GLOBAL', 'CreateBackBullet'),
                91: ('LOAD_ATTR', 'Action_DestroyBullet'),
                104: ('JUMP_ABSOLUTE', 3), 108: ('LOAD_GLOBAL', 'ClearDistanceCheck')}
    for offset, value in expected.items():
        assert (rows[offset].opname, rows[offset].argval) == value, offset
    assert not any(row.opname == 'BREAK_LOOP' for row in instructions)
    virtual = 'gcore/spells/meiguoduizhang_spl1.py'
    bodies = functions(virtual, ('DistanceCheckAndBack', 'ClearDistanceCheck',
                                  '_OnGoBulletDestroyCb', 'SpellLaunchMissile', 'CreateBackBullet'))
    return dict(classification='CONFIRMED source/bytecode; native callback ordering UNKNOWN',
                source=source.PINS[virtual], image=IMAGE.relative_to(ROOT).as_posix(),
                image_sha256=EXPECTED, function='DistanceCheckAndBack',
                assertions={str(offset): list(value) for offset, value in expected.items()},
                functions={name: hashlib.sha256(body.encode()).hexdigest() for name, body in bodies.items()},
                conclusions=dict(wait_ms=100, comparison='strict 3D length < distance keeps polling; equality/excess creates return bullet',
                                 inside='continue polling',
                                 outside='create return bullet, destroy outbound, jump back to loop',
                                 explicit_loop_break=False,
                                 teardown='outbound destroy callback calls ClearDistanceCheck, which stops/deletes target and caster handles'),
                required_gates=['Native destroy callback timing and self-cancellation ownership',
                                'Crash-unit projectile, obstacle/unit collision and target socket positions',
                                'Smart-guided and physical-acceleration return bullets',
                                'Bullet create/update/destroy replication and default spell event dispatch'],
                approval='OD-A1 option A approves selection and crash-free spl2 only, not these bullet consumers',
                limitations='No production skill port, live input, native probe or new geometry approval')


if __name__ == '__main__':
    value = derive()
    if '--write' in sys.argv:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    else:
        assert json.loads(TARGET.read_text()) == value
    print('Shield distance-check loop and destroy-callback cancellation verified as bytecode data')
