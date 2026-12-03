"""Read the promoted level-up buff and callback template as hash-gated literal data."""
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / 'phase7k0-kit-contract'))
import source
from compressed_effect_rows import expand_rows

CALLBACK_PATH = 'game_data/BuffCallbackProto.py'
CALLBACK_SHA = '855fd3272c66f4cda095b21ccbf6b24d16b43d0c2c9a2d3d5be7cefe07a00322'
TARGET = HERE / 'level_up_source_contract.json'


def derive():
    path, tier = source.view.resolve(CALLBACK_PATH)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == CALLBACK_SHA, 'callback table drift'
    constants = source.lit.load_consts(path)
    callbacks = expand_rows(source.lit.literal(constants['DataList'], constants))
    source.validate(callbacks)
    spell = source.merged('SpellProto')[10013]
    buff = source.merged('BuffProto')[100130]
    callback = callbacks[buff['callback']['code']]
    assert spell['code'] == 'common_lv_up' and spell['active'] is False
    assert spell['buff_id'] == (100130,)
    assert buff['max_duration'] == 1000 and buff['callback']['cd'] == 5000
    assert buff['damage'][0]['type'] == 5
    assert buff['damage'][0]['base'] == {'lambda': 'lambda level: 0'}
    assert buff['damage'][0]['self_bonus'][0]['power'] == {'lambda': 'lambda level: 0'}
    assert callback == dict(damage_proto_idx=(0,), damage_target_type=2, damage_use_amount=True,
                            damage_use_buff_proto=True, effect='damage', event='tick', tick_first_frame=False)
    return dict(classification='CONFIRMED promoted recovered data; gameplay/dedicated-server parity UNKNOWN',
                spell_id=10013, buff_id=100130, callback_code=buff['callback']['code'],
                max_duration_ms=buff['max_duration'], callback_interval_ms=buff['callback']['cd'],
                callback=callback, cure_base_zero=True, cure_bonus_power_zero=True,
                first_tick_after_expiry=True,
                callback_source=dict(path=path.relative_to(ROOT).as_posix(), tier=tier, sha256=CALLBACK_SHA),
                historical_sources={key: source.PINS[key] for key in sorted(source.PINS)
                                    if re.fullmatch(r'game_data/\w*(?:SpellProto|BuffProto)\.py', key)},
                implementation='OPEN: periodic buff callback and passive learning/activation not ported')


if __name__ == '__main__':
    result = json.loads(json.dumps(derive()))
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == result
        print('Level-up source data and callback mapping match')
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(result, indent=2) + '\n')
