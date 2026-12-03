"""Check decompiler fallthrough against pinned Python-2 bytecode without executing it."""
import argparse
import hashlib
import json
from pathlib import Path

from xdis.bytecode import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMAGE = ROOT / 'dump/script-decoder/full-recovery/original/part7/outputs/84b05cb8/normalized.pyc'
EXPECTED = '3fef64a0999ad8afb80e57bc763fd759c501e61fa79c35eb953db62278ddf6d1'
TARGET = HERE / 'modifier_branches.json'
RETURNS = {'UpdateAttr': (593, 9), '_UpdateMutexAttr': (858, 4)}


def derive():
    assert hashlib.sha256(IMAGE.read_bytes()).hexdigest() == EXPECTED, 'bytecode drift'
    version, _, _, module, *_ = load_module(str(IMAGE))
    assert version[:2] == (2, 7)
    pending, found = [module], {}
    while pending:
        code = pending.pop()
        pending.extend(value for value in code.co_consts if hasattr(value, 'co_code'))
        if code.co_name not in RETURNS:
            continue
        assert code.co_name not in found
        target, count = RETURNS[code.co_name]
        rows = list(Bytecode(code, opcode_27))
        by_offset = {row.offset: row for row in rows}
        assert (by_offset[target].opname, by_offset[target].argval) == ('LOAD_GLOBAL', 'True')
        assert by_offset[target + 3].opname == 'RETURN_VALUE'
        incoming = [row.offset for row in rows if 'JUMP' in row.opname and row.argval == target]
        assert len(incoming) == count
        found[code.co_name] = dict(return_true_offset=target, incoming_jumps=incoming)
    assert set(found) == set(RETURNS)
    return (json.dumps(dict(evidence='CONFIRMED bytecode control flow only; no recovered code execution',
                            image_sha256=EXPECTED, functions=found), indent=2, sort_keys=True) + '\n').encode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    value = derive()
    if args.check:
        assert TARGET.read_bytes() == value, 'branch evidence drift'
    else:
        TARGET.write_bytes(value)
    print('PASS: pinned modifier branch returns')
