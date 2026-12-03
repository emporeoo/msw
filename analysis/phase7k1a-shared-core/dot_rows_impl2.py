"""Extract an actual DOT damage row as data; do not activate its buff or module."""
import json
from pathlib import Path
import sys

from extract_core_data import source_module, clean

TARGET = Path(__file__).with_suffix('.json')


def derive():
    source = source_module()
    buffs = source.merged('BuffProto')
    count = sum(bool(row.get('is_dot')) for buff in buffs.values() for row in buff.get('damage', ()))
    row = clean(buffs[1010041101]['damage'][0])
    assert row['is_dot'] is True and row['type'] == 1
    return dict(classification='CONFIRMED literal DOT row; no buff/module or client activation',
        source_pins={key: value for key, value in source.PINS.items() if 'BuffProto' in key},
        dot_rows=count, buff_id=1010041101, damage=row)


if __name__ == '__main__':
    value = derive()
    if '--check' in sys.argv:
        assert json.loads(TARGET.read_text()) == value
    else:
        with TARGET.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(value, indent=2) + '\n')
    print('Actual source DOT row extracted without activation')
