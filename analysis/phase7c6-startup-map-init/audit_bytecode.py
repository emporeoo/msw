"""Inspect startup code objects without importing or executing game code."""
import hashlib
import json
from pathlib import Path

from xdis import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
TARGETS = {
    '61ccb70a': ('CoreGameUpdate', 'CoreGameUpdateFrame'),
    '916b9d2b': ('StartServerGame',),
    'b5abcd99': ('NotifyTickTimeSync.RunNotify', 'NotifyInitMapVisual.RunNotify'),
    'f5eb33f9': ('CreateActorForPlayer', 'CreateActorWithBattleMember', 'CreateActor'),
    'e79e8312': ('NotifyCreateActor.PackParms', 'NotifyCreateActor.UnpackParms'),
    '93d8a3c6': ('GuidMgr.NewGuid',),
    '6832c884': ('CreateHeroForPlayer', 'CreateServerUnit'),
    '01913d0a': ('NotifyCreateUnit.PackParms', 'NotifyCreateUnit.UnpackParms',
                 'NotifySetMainUnit.RunNotify', 'NotifyBuildingStartDelayShow.RunNotify'),
    '59510414': ('PackBaseData', 'UnpackBaseData'),
    '0fed64ac': ('PackModData',),
    '1a331826': ('CreateBuildings',),
    '0e90aec8': ('InitGrasses', 'CreateGrass'),
    'd3eb7bf7': ('MapSystem.MapInit',),
    '46d3aa69': ('MapVisual.MapInit',),
}


def walk(code, prefix=''):
    name = prefix + '.' + code.co_name
    yield name, code
    for value in code.co_consts:
        if hasattr(value, 'co_code'): yield from walk(value, name)


if __name__ == '__main__':
    sources = json.loads((OUT / 'source_evidence.json').read_text())
    details = []
    for stem, names in TARGETS.items():
        row = next(r for r in sources if r['stem'] == stem)
        path = ROOT / row['pyc_path']
        found = []
        for name, code in walk(load_module(str(path))[3]):
            if not any(name.endswith('.' + target) for target in names): continue
            found.append(name)
            details.append(dict(stem=stem, method=name, arguments=list(code.co_varnames[:code.co_argcount]),
                argcount=code.co_argcount, pyc_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                instructions=[dict(offset=i.offset, opcode=i.opname, argument=i.argrepr)
                              for i in Bytecode(code, opcode_27)]))
        assert len(found) == len(names), (stem, found, names)
    (OUT / 'private/bytecode-details.json').write_text(json.dumps(details, indent=2) + '\n')
    summaries = [{k: v for k, v in row.items() if k != 'instructions'} for row in details]
    (OUT / 'bytecode_audit.json').write_text(json.dumps(summaries, indent=2) + '\n')
    initial = next(r for r in details if r['method'].endswith('.StartServerGame'))
    attrs = [i['argument'] for i in initial['instructions'] if i['opcode'] == 'LOAD_ATTR']
    ordered = ['CreateActorForPlayer', 'CreateHeroForPlayer', 'CreateBuildings', 'InitGrasses', 'MapInit']
    assert [attrs.index(n) for n in ordered] == sorted(attrs.index(n) for n in ordered)
    assert next(r for r in details if r['method'].endswith('NotifyInitMapVisual.RunNotify'))['argcount'] == 0
    assert next(r for r in details if r['method'].endswith('NotifyCreateActor.PackParms'))['argcount'] == 1
    print('Verified', len(details), 'active startup methods and required source ordering')
