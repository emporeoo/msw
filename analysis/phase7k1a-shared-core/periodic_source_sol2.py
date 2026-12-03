"""Derive the actual level-up buff's neutral periodic callback, without source execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_core_data import source_module, clean
from level_up_source_contract import CALLBACK_PATH, CALLBACK_SHA
from compressed_effect_rows import expand_rows

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = HERE / 'periodic_source_sol2.json'
PRODUCTION = ROOT / 'server/combat_gateway/kit_buff_callback_data.json'


def derive():
    source = source_module()
    path, tier = source.view.resolve(CALLBACK_PATH)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == CALLBACK_SHA
    constants = source.lit.load_consts(path)
    callbacks = expand_rows(source.lit.literal(constants['DataList'], constants))
    source.validate(callbacks)
    buff = clean(source.merged('BuffProto')[100130])
    callback = clean(callbacks[buff['callback']['code']])
    assert buff['max_duration'] == 1000 and buff['callback']['cd'] == 5000
    assert callback == dict(damage_proto_idx=[0], damage_target_type=2, damage_use_amount=True,
                            damage_use_buff_proto=True, effect='damage', event='tick', tick_first_frame=False)
    functions = {}
    for virtual, names in {
        'gcore/systems/buff_system.py': ('ApplyBuffCallback', 'AddBuffFromProto', 'DelBuffFromUnit'),
        'gcore/systems/buff_cb_system.py': ('ApplyBuffBindEvent', '_Yield_BuffCbEvent_TICK',
            '_BuffBindEvent_Effect_damage', '_Get_Target', '_CalBuffExpectCureInfo'),
    }.items():
        text = source.text(virtual)
        lines = text.splitlines()
        found = {node.name: hashlib.sha256('\n'.join(lines[node.lineno-1:node.end_lineno]).encode()).hexdigest()
                 for node in ast.walk(ast.parse(source.parsable(text)))
                 if isinstance(node, ast.FunctionDef) and node.name in names}
        assert set(found) == set(names)
        functions[virtual] = found
    return dict(classification='CONFIRMED source100130 periodic callback; no passive activation',
                buffs={'100130': buff}, callbacks={buff['callback']['code']: callback},
                functions=functions, source_pins=source.PINS,
                callback_source=dict(sha256=CALLBACK_SHA, tier=tier),
                boundary='Exact100130 proto, neutral clock, buff-target zero health cure; other callback effects refused')


if __name__ == '__main__':
    value = derive()
    public = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    runtime = (json.dumps({key: value[key] for key in ('buffs', 'callbacks')}, sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == public and PRODUCTION.read_bytes() == runtime
    else:
        for path, data in ((TARGET, public), (PRODUCTION, runtime)):
            with path.open('xb') as stream:
                stream.write(data)
    print('Source100130 callback data and first-tick-after-expiry contract reproduced')
