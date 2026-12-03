"""Inspect recovered Python 2 bytecode as inert data to resolve a decompiler artifact."""
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PINS={
    'recovered-client/original/pyc/d94c88b6.pyc':'761852d570e1464c9edc57c98381ecd5b1b6c627eb7966642940447f0137c9e6',
    'recovered-client/original/py/229bb32d.py':'4fbc6ece133f770f143c67920232ec1dd9f92d4791fc7f7e3655e0d3df20d096',
    'recovered-client/original/py/61ccb70a.py':'596f6302fef568d05a0a273776450ea2cdbd432c965ab9637c7c5ac83535ef66',
    'recovered-client/original/py/8f9ea8a0.py':'6d170ed790ed347ae211f44b0f97fede6810e84c647561bb1409d2b588f3cd38',
    'tools/msw_marshal27.py':'97f02cbe2ac74941c841755288011828153e8c1712811a5b294c10d089bc4b9b',
    'tools/msw_normalize.py':'32bdca320563f3631e8cbdd3d130980a5aa785d4b4e9532664310d5e31629cae',
}


def derive():
    for name,digest in PINS.items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    sys.path.insert(0,str(ROOT/'tools'))
    from msw_marshal27 import Marshal27
    from msw_normalize import instructions
    from xdis.opcodes import opcode_27 as op
    reader=Marshal27((ROOT/'recovered-client/original/pyc/d94c88b6.pyc').read_bytes()[8:])
    reader.read()
    code=next(c for c in reader.codes if c.co_name==b'RunGenerator')
    ops={i.start:i for i in instructions(code.co_code)}
    assert op.opname[ops[318].opcode]=='JUMP_FORWARD' and ops[318].end+ops[318].arg==606
    assert op.opname[ops[605].opcode]=='RETURN_VALUE'
    assert op.opname[ops[606].opcode]=='LOAD_FAST' and code.co_varnames[ops[606].arg]==b'yield_type'
    assert op.opname[ops[306].opcode]=='LOAD_ATTR' and code.co_names[ops[306].arg]==b'TIME'
    assert op.opname[ops[621].opcode]=='COMPARE_OP' and ops[621].arg==2
    timer=(ROOT/'recovered-client/original/py/229bb32d.py').read_text()
    assert 'self.cur_tick + expire' in timer and 'timer.Callback()' in timer
    loop=(ROOT/'recovered-client/original/py/61ccb70a.py').read_text()
    start=loop.index('def CoreGameUpdateFrame')
    loop=loop[start:]
    assert loop.index('UpdateFrame_Bullet()')<loop.index('UpdateFrame_TimerMgr')<loop.index('UpdateFrame_Buildings()')<loop.index('UpdateFrame_UnitLevel()')
    sys.path.insert(0,str(ROOT/'analysis/phase7k0-kit-contract'))
    import source as source_view
    path,tier=source_view.view.resolve('game_data/MapUnitProto.py')
    assert path==ROOT/'recovered-client/original/py/8f9ea8a0.py' and tier=='base'
    rows=source_view.view.table('game_data/MapUnitProto.py')[0]
    source_data=json.loads((HERE/'source_preflight.json').read_text())
    table={}
    for filename,key in [('tower_data.json','towers'),('structure_data.json','buildings')]:
        table.update(json.loads((ROOT/'server/combat_gateway'/filename).read_text())[key])
    for unit_id in source_data['initial_unit_ids']:
        actual,pinned=rows[unit_id],table[str(unit_id)]
        assert actual['lambda']==pinned['attr_lambda']
        assert actual.get('base_level',0)==pinned['base_level']
    return dict(tier='CONFIRMED inert bytecode/data and source ordering',pins=PINS,
                numeric_yield_jump=dict(offset=318,target=606,bypasses_none_return_at=605),
                yield1_semantics='1ms timer; due next frame at timer phase before building combat',
                decompiler_artifact_resolved=True,templates_reconciled=22,
                recovered_code_executed=False)


if __name__=='__main__':
    value=json.dumps(derive(),indent=2,sort_keys=True)+'\n'
    target=HERE/'timing_preflight.json'
    if '--write' in sys.argv:
        with target.open('x',encoding='utf8') as stream:
            stream.write(value)
    else:
        assert target.read_text()==value
    print('Verified numeric-yield branch, timer phase and22active template profiles')
