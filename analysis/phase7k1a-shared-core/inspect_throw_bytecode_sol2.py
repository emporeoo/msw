"""Inspect a pinned shield-throw branch as bytecode data, never as host code."""
import hashlib
import json
from pathlib import Path

from xdis.bytecode import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'dump/script-decoder/full-recovery/original/part6/outputs/bd3b1ef4/normalized.pyc'
EXPECTED = '77ac6ab101aa83516df4c958c11fb040e642719e3093c1c98068b5d6df0363ce'
TARGET = Path(__file__).with_name('throw_branch_sol2.json')


def instructions():
    assert hashlib.sha256(IMAGE.read_bytes()).hexdigest() == EXPECTED
    version, _, _, module, *_ = load_module(str(IMAGE))
    assert version[:2] == (2, 7)
    codes = [code for code in module.co_consts if hasattr(code, 'co_code')
             and code.co_name == '_TryCreateNextGoBullet']
    assert len(codes) == 1
    return list(Bytecode(codes[0], opcode_27))


def derive():
    rows = {row.offset: row for row in instructions()}
    expected = {
        9: ('LOAD_FAST', 'last_target'), 12: ('POP_JUMP_IF_TRUE', 21),
        15: ('LOAD_CONST', None), 18: ('JUMP_FORWARD', 27),
        21: ('LOAD_FAST', 'last_target'), 24: ('BUILD_TUPLE', 1),
        27: ('STORE_FAST', 'ignore_list'), 154: ('STORE_FAST', 'target_list'),
        157: ('LOAD_FAST', 'target_list'), 160: ('POP_JUMP_IF_TRUE', 254),
        163: ('LOAD_FAST', 'last_target'), 166: ('POP_JUMP_IF_FALSE', 188),
        169: ('LOAD_GLOBAL', 'CreateExtraBullet'), 185: ('JUMP_FORWARD', 250),
        228: ('LOAD_GLOBAL', 'CreateBackBullet'), 253: ('RETURN_VALUE', None),
        254: ('LOAD_FAST', 'target_list'), 257: ('LOAD_ATTR', 'sort'),
        279: ('LOAD_FAST', 'target_list'), 285: ('BINARY_SUBSCR', None),
        355: ('LOAD_ATTR', 'Action_CreateSmartGuidedBullet'),
    }
    for offset, value in expected.items():
        assert (rows[offset].opname, rows[offset].argval) == value, offset
    return dict(classification='CONFIRMED Python2 bytecode control flow; no native/live proof',
                image=IMAGE.relative_to(ROOT).as_posix(), image_sha256=EXPECTED,
                function='_TryCreateNextGoBullet',
                assertions={str(offset): list(value) for offset, value in expected.items()},
                conclusion={
                    'ignore_list': 'None without last_target, otherwise tuple containing last_target',
                    'selection': 'always performed before testing whether target_list is empty',
                    'targets_present': 'sort targets then create guided bullet, regardless of last_target truth',
                    'empty_with_last': 'create extra bullet then return',
                    'empty_without_last': 'rotate movement direction and create back bullet then return'},
                limitation='Bullet geometry/replication/animation closure remains unimplemented; no live allowlist expansion')


if __name__ == '__main__':
    import sys
    value = derive()
    if '--write' in sys.argv:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    else:
        assert json.loads(TARGET.read_text()) == value
    print('Shield-throw target branch verified against pinned bytecode')
