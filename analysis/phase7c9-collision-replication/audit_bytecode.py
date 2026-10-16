"""Inspect normalized Python 2.7 code without executing recovered game code."""
import hashlib
import json
from pathlib import Path

from xdis import Bytecode
from xdis.load import load_module
from xdis.opcodes import opcode_27

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
TARGETS = {
    '916b9d2b': ('StartServerGame',),
    '61ccb70a': ('CoreGameUpdate', 'CoreGameUpdateFrame', 'CoreGameMovementUpdate_Interpolation',
                 'CoreGameMovementUpdateOne_Interpolation', 'MapperMoveOneStep4Server'),
    'b5abcd99': ('NotifyStartCombatVX.PreNotify', 'NotifyStartCombatVX.RunNotify', 'NotifyTickTimeSync.RunNotify'),
    '6832c884': ('SyncGoldPer5Sec',),
    'aaaea201': ('VisualUpdateFrame',),
    'f4e6c5de': ('SetInputAction', 'UpdateFrame_InputVisual'),
    '85d433af': ('NotifySetInputAction.RunNotify', 'NotifyPing.RunNotify'),
    'ba7dd511': ('NotifyPosToAllList.RunNotify', 'NotifyPosToAll.RunNotify', 'NotifyPosToAll.ResetUnitPos'),
    '01913d0a': ('NotifyPong.RunNotify',),
    '240048e3': ('Action_SetParentTile', 'Action_ReleaseLayerTile'),
    '2a7b0d3f': ('InitMapQuanshuiTrigger', '_MapQuanshuiTriggerCb', '_AddQuanshuiCommonBuff'),
    '3bf1b4b8': ('YieldUpdateBuffAttrRatio', 'ModifyBuffAttr'),
    '61300108': ('unitInitForMapper',),
    '835127e4': ('moveSetRockerO',),
    '7d81771c': ('SetParentTile','AddUnitSightByFaction','RemoveUnitSightByFaction'),
    '85a212ac': ('NotifyPlayers','NotifyPlayersNotSendToWatch'),
    '2a773c5f': ('reset_client','get_rdcnt'),
    '947ac97c': ('call_notify_method',),
}


def walk(code, prefix=''):
    name = prefix + '.' + code.co_name
    yield name, code
    for value in code.co_consts:
        if hasattr(value, 'co_code'):
            yield from walk(value, name)


if __name__ == '__main__':
    details = []
    active = {row['stem']: row for row in json.loads((OUT / 'source_evidence.json').read_text())}
    for stem, targets in TARGETS.items():
        path = ROOT / active[stem]['pyc_path']
        found = []
        for name, code in walk(load_module(str(path))[3]):
            if not any(name.endswith('.' + target) for target in targets):
                continue
            found.append(name)
            details.append(dict(stem=stem, method=name, arguments=list(code.co_varnames[:code.co_argcount]),
                source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                instructions=[dict(offset=i.offset, opcode=i.opname, argument=i.argrepr)
                              for i in Bytecode(code, opcode_27)]))
        assert len(found) >= len(targets), (stem, found)
    (OUT / 'private/bytecode-details.json').write_text(json.dumps(details, indent=2) + '\n')
    (OUT / 'bytecode_audit.json').write_text(json.dumps(dict(methods=[{k:v for k,v in d.items()
        if k != 'instructions'} for d in details], recovered_code_executed=False), indent=2) + '\n')
    print('Inspected', len(details), 'normalized methods; no recovered game code executed')
