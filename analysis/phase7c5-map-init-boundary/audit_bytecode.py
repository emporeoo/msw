"""Inspect active loading/startup bytecode as data without running game code."""
import hashlib
import json
from pathlib import Path

from xdis import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
TARGETS = {
    '85d433af': ('NotifyPlayerLoadingPercent.RunNotify', 'NotifyPlayerFinishLoading.RunNotify'),
    '916b9d2b': ('StartServerGame', 'PlayerFinishLoading', 'StartLoading'),
    '61ccb70a': ('CoreGameUpdate',),
    '03257f9c': ('IsMemberFinishLoading',),
    'b5abcd99': ('NotifyInitMapVisual.RunNotify', 'NotifyLoadingPercent.RunNotify'),
    'd3eb7bf7': ('MapSystem.MapInit',),
}


def walk(code, prefix=''):
    name = prefix + '.' + code.co_name
    yield name, code
    for value in code.co_consts:
        if hasattr(value, 'co_code'):
            yield from walk(value, name)


if __name__ == '__main__':
    sources = json.loads((OUT / 'source_evidence.json').read_text())
    records = []
    for stem, names in TARGETS.items():
        row = next(r for r in sources if r['stem'] == stem)
        pyc = ROOT / row['pyc_path']
        for name, code in walk(load_module(str(pyc))[3]):
            if not any(name.endswith('.' + target) for target in names):
                continue
            records.append(dict(stem=stem, method=name, argcount=code.co_argcount,
                arguments=list(code.co_varnames[:code.co_argcount]),
                pyc_sha256=hashlib.sha256(pyc.read_bytes()).hexdigest(),
                instructions=[dict(offset=i.offset, opcode=i.opname, argument=i.argrepr)
                              for i in Bytecode(code, opcode_27)]))
    assert len(records) == 10
    map_init = next(r for r in records if r['method'].endswith('NotifyInitMapVisual.RunNotify'))
    assert map_init['argcount'] == 0
    startup = next(r for r in records if r['method'].endswith('.StartServerGame'))
    attrs = [i['argument'] for i in startup['instructions'] if i['opcode'] == 'LOAD_ATTR']
    ordered = ['CreateActorForPlayer', 'CreateHeroForPlayer', 'CreateBuildings', 'InitGrasses', 'MapInit']
    assert [attrs.index(name) for name in ordered] == sorted(attrs.index(name) for name in ordered)
    assert any(i['opcode'] == 'LOAD_CONST' and 'NotifyTickTimeSync' in i['argument']
               for i in startup['instructions'])
    (OUT / 'private/bytecode-details.json').write_text(json.dumps(records, indent=2) + '\n')
    for row in records:
        row['instructions'] = [i for i in row['instructions'] if i['opcode'] in
                               ('LOAD_ATTR', 'LOAD_CONST', 'STORE_ATTR', 'COMPARE_OP')]
    (OUT / 'bytecode_audit.json').write_text(json.dumps(records, indent=2) + '\n')
    print('10 active methods verified; zero-argument409 follows startup entities')
