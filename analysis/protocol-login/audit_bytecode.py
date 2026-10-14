"""Disassemble preserved Python 2.7 code objects as data; never construct functions."""
import hashlib
import json
from pathlib import Path
from xdis import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
targets = {'2a773c5f': {'seed_reply', '_send_session_key', 'start_game'}, '76eb299e': {'_ConnectFailed', 'RefreshLoginServerEntry'}, 'd25f6b0e': {'TryLoginGameResult', 'login'}}

def walk(code):
    yield code
    for value in code.co_consts:
        if hasattr(value, 'co_code'):
            yield from walk(value)

results = []
for stem, names in targets.items():
    path = ROOT / 'recovered-client/original/pyc' / (stem + '.pyc')
    code = load_module(str(path))[3]
    for target in walk(code):
        if target.co_name not in names:
            continue
        items = []
        for ins in Bytecode(target, opcode_27):
            items.append({'offset': ins.offset, 'opname': ins.opname, 'arg': ins.arg, 'argrepr': ins.argrepr})
        results.append({'stem': stem, 'function': target.co_name, 'pyc_sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'names': list(target.co_names), 'varnames': list(target.co_varnames), 'instructions': items})
retry = next(item for item in results if item['function'] == '_ConnectFailed')
checks = {
    'session_key_seed_attribute': any(item['function'] == '_send_session_key' and any(ins['opname'] == 'LOAD_ATTR' and ins['argrepr'] == 'seed' for ins in item['instructions']) for item in results),
    'result_has_no_SUCC_symbol': all('SUCC' not in item['names'] for item in results if item['function'] == 'TryLoginGameResult'),
    'start_game_timeout_parameter': next(item for item in results if item['function'] == 'start_game')['varnames'][1] == 'timeout',
    'retry_branches_jump_past_cleanup': all(any(ins['offset'] == offset and ins['opname'] == 'JUMP_FORWARD' and ins['argrepr'] == 'to 580' for ins in retry['instructions']) for offset in [387, 480]),
    'method': 'xdis load_module and Bytecode, no eval/exec/import of game code'
}
(OUT / 'bytecode_audit.json').write_text(json.dumps({'checks': checks, 'functions': results}, indent=2) + '\n', encoding='utf-8')
print(json.dumps(checks, indent=2))
print([(r['function'], len(r['instructions'])) for r in results])
