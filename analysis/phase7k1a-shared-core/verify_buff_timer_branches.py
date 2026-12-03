"""Verify per-amount timer exits against pinned Python-2 bytecode, without execution."""
import hashlib
import json
from pathlib import Path
import sys

from xdis.bytecode import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMAGE = ROOT / 'dump/script-decoder/full-recovery/original/part1/outputs/3bf1b4b8/normalized.pyc'
EXPECTED = '17d0b76a47152eaca0e12d086a30b77b4c5ba00eceae1abbf1d80ed4d5151323'
TARGET = HERE / 'buff_timer_branches.json'


def derive():
    assert hashlib.sha256(IMAGE.read_bytes()).hexdigest() == EXPECTED, 'bytecode drift'
    version, _, _, module, *_ = load_module(str(IMAGE))
    assert version[:2] == (2, 7)
    pending, found = [module], []
    while pending:
        code = pending.pop()
        pending.extend(value for value in code.co_consts if hasattr(value, 'co_code'))
        if code.co_name == 'ResetBuffDuration':
            found.append(code)
    assert len(found) == 1
    rows = {row.offset: row for row in Bytecode(found[0], opcode_27)}
    assert (rows[666].opname, rows[666].argval) == ('LOAD_GLOBAL', 'True')
    assert rows[669].opname == 'RETURN_VALUE'
    for offset in (289, 352):
        assert (rows[offset].opname, rows[offset].argval) == ('JUMP_FORWARD', 666)
    assert (rows[198].opname, rows[198].argval) == ('SETUP_LOOP', 666)
    assert (rows[138].opname, rows[138].argval) == ('POP_JUMP_IF_FALSE', 292)
    assert (rows[310].opname, rows[310].argval) == ('POP_JUMP_IF_FALSE', 355)
    return dict(classification='CONFIRMED bytecode control flow; no recovered execution',
                image=IMAGE.relative_to(ROOT).as_posix(), image_sha256=EXPECTED,
                function='ResetBuffDuration', multi_loop_exit=289,
                decrement_refresh_exit=352, shared_return_true=666,
                ordinary_expiry_branch=391,
                conclusion='Both per-amount branches bypass ordinary whole-buff expiry creation')


if __name__ == '__main__':
    result = derive()
    if '--write' in sys.argv:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(result, indent=2) + '\n')
    else:
        assert json.loads(TARGET.read_text()) == result
    print('Pinned buff timer branch exits verified')
