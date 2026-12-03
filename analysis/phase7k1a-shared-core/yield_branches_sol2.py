"""Verify coroutine dispatch jumps from pinned Python2 bytecode, never execution."""
import hashlib
import json
from pathlib import Path
import sys

from xdis.bytecode import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

ROOT = Path(__file__).resolve().parents[2]
IMAGE = ROOT / 'dump/script-decoder/full-recovery/original/part1/outputs/d94c88b6/normalized.pyc'
EXPECTED = '761852d570e1464c9edc57c98381ecd5b1b6c627eb7966642940447f0137c9e6'
SOURCE = ROOT / 'recovered-client/original/py/d94c88b6.py'
SOURCE_SHA = '60f10a56daddf079bafec6200d560f6fdc559e9790ee1176b67e2440e2389dcd'
TARGET = Path(__file__).with_suffix('.json')


def derive():
    assert hashlib.sha256(IMAGE.read_bytes()).hexdigest() == EXPECTED
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_SHA
    version, _, _, module, *_ = load_module(str(IMAGE))
    assert version[:2] == (2, 7)
    pending, found = [module], []
    while pending:
        code = pending.pop()
        pending.extend(value for value in code.co_consts if hasattr(value, 'co_code'))
        if code.co_name == 'RunGenerator':
            found.append(code)
    assert len(found) == 1
    rows = {row.offset: row for row in Bytecode(found[0], opcode_27)}
    expected = {294: ('POP_JUMP_IF_FALSE', 321), 318: ('JUMP_FORWARD', 606),
                339: ('POP_JUMP_IF_FALSE', 366), 363: ('JUMP_FORWARD', 606),
                384: ('POP_JUMP_IF_FALSE', 420), 417: ('JUMP_FORWARD', 606),
                438: ('POP_JUMP_IF_FALSE', 465), 462: ('JUMP_FORWARD', 606),
                480: ('POP_JUMP_IF_FALSE', 507), 504: ('JUMP_FORWARD', 606),
                516: ('POP_JUMP_IF_FALSE', 571), 580: ('LOAD_ATTR', 'NONE'),
                592: ('LOAD_ATTR', 'RunGenerator'), 605: ('RETURN_VALUE', None),
                606: ('LOAD_FAST', 'yield_type'), 618: ('LOAD_ATTR', 'TIME'),
                676: ('POP_JUMP_IF_FALSE', 1183), 703: ('LOAD_ATTR', 'NewTimer'),
                715: ('LOAD_ATTR', '_YieldTimerCallback'),
                906: ('LOAD_ATTR', 'FUNC'), 1003: ('LOAD_ATTR', 'RegisterCallback'),
                1066: ('LOAD_ATTR', 'GENETATOR_FUNC'), 1078: ('LOAD_ATTR', 'is_stop'),
                1125: ('LOAD_ATTR', 'RegisterCallback'), 1186: ('RETURN_VALUE', None)}
    for offset, value in expected.items():
        assert (rows[offset].opname, rows[offset].argval) == value, offset
    return dict(classification='CONFIRMED Python2 bytecode control flow; no native/live proof',
                image=IMAGE.relative_to(ROOT).as_posix(), image_sha256=EXPECTED,
                source=SOURCE.relative_to(ROOT).as_posix(), source_sha256=SOURCE_SHA,
                assertions={str(offset): list(value) for offset, value in expected.items()},
                conclusion='Numeric/tuple/list/raw-generator/handle branches jump over immediate recursive fallback into dispatch; None/unknown resume immediately; numeric zero logs then leaves no timer',
                boundary='Source manager only; unit-bound scaling, unsupported yield modes and gameplay consumers need separate closure')


if __name__ == '__main__':
    value = derive()
    if '--write' in sys.argv:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    else:
        assert json.loads(TARGET.read_text()) == value
    print('Coroutine dispatch bytecode branches verified')
