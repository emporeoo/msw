"""Resolve the true-confirm branch without executing recovered game code."""
import hashlib
import json
from pathlib import Path

from xdis import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def walk(code):
    yield code
    for value in code.co_consts:
        if hasattr(value, 'co_code'):
            yield from walk(value)


if __name__ == '__main__':
    source = next(r for r in json.loads((OUT / 'source_evidence.json').read_text())
                  if r['stem'] == 'e463b7d4')
    path = ROOT / source['pyc_path']
    method = next(c for c in walk(load_module(str(path))[3]) if c.co_name == 'PlayerConfirmSelectHero')
    instructions = {i.offset: i for i in Bytecode(method, opcode_27)}
    assert instructions[236].opname == 'POP_JUMP_IF_FALSE' and instructions[236].argval == 320
    assert instructions[200].opname == 'STORE_ATTR' and instructions[200].argval == 'select_status'
    assert instructions[317].opname == 'STORE_ATTR' and instructions[317].argval == 'select_status'
    result = dict(method='PlayerConfirmSelectHero', stem='e463b7d4',
        pyc_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        inspection='xdis data-only bytecode inspection',
        true_confirmation='assign CONFIRM2 at200; human branch236 jumps to320',
        cancellation='only false-confirm branch261..317 assigns SELECT1',
        result='true confirmation emits1406 with statusCONFIRM2; does not reset status',
        selected_instructions=[dict(offset=i.offset, opcode=i.opname, argument=i.argrepr)
                               for offset, i in instructions.items() if offset in (194, 200, 212, 236, 255, 261, 267, 295, 302, 317, 320)])
    (OUT / 'bytecode_audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print('True-confirm branch skips cancellation; no game code executed')
