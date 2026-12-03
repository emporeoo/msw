"""Extract actual DOT callback rows; movement-dependent rows retain their gate."""
import hashlib
import json
from pathlib import Path
import sys

from extract_core_data import source_module, clean
from periodic_source_sol2 import derive as periodic_source
from level_up_source_contract import CALLBACK_PATH, CALLBACK_SHA
from compressed_effect_rows import expand_rows

HERE = Path(__file__).resolve().parent
TARGET = HERE / 'dot_callback_source_c3.json'
PRODUCTION = HERE.parents[1] / 'server/combat_gateway/kit_buff_dot_data.json'


def derive():
    source = source_module()
    buffs = {str(key): clean(row) for key, row in source.merged('BuffProto').items()
             if any(damage.get('is_dot') for damage in row.get('damage', ()))}
    assert len(buffs) == 8
    supported = {key: row for key, row in buffs.items() if not row.get('attr')}
    assert set(supported) == {'3011610', '1021131', '1021132', '1021133', '1021134', '1021135'}
    previous = periodic_source()
    path, tier = source.view.resolve(CALLBACK_PATH)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == CALLBACK_SHA
    constants = source.lit.load_consts(path)
    callbacks = expand_rows(source.lit.literal(constants['DataList'], constants))
    callback = clean(callbacks['cb_buff_tick'])
    assert callback['damage_use_buff_proto'] and callback['damage_use_amount']
    assert callback['damage_target_type'] == 2 and callback['tick_first_frame']
    assert all(row['callback']['code'] == 'cb_buff_tick' and row['callback']['cd'] > 0
               and len(row['damage']) == 1 and row.get('max_amount', 1) == 1
               for row in supported.values())
    return dict(classification='CONFIRMED source periodic DOT buff mechanism; no hero/module activation',
        buffs=supported, callbacks={'cb_buff_tick': callback},
        blocked={key: dict(reason='speed attribute consumer remains native-gated', proto=row)
                 for key, row in buffs.items() if key not in supported},
        source_pins=previous['source_pins'], functions=previous['functions'],
        callback_source=previous['callback_source'],
        rules=['Neutral unit-bound waits, with an immediate first tick unlike source100130',
               'Action_DealDamage uses buff-owned caster/Spell and amount ratio, subtype BUFF, is_debuff True',
               'Damage row is_show_text controls text; DOT suppresses hit flash and exposure',
               'No native variable-speed, slow, hero module or live allowlist consumer is added'])


if __name__ == '__main__':
    value = derive()
    public = (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    runtime = (json.dumps({key: value[key] for key in ('buffs', 'callbacks')},
                          sort_keys=True, indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == public and PRODUCTION.read_bytes() == runtime
    else:
        for path, content in ((TARGET, public), (PRODUCTION, runtime)):
            with path.open('xb') as stream:
                stream.write(content)
    print('Six source DOT rows verified; two movement-dependent rows remain gated')
