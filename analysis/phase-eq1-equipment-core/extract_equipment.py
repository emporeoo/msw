"""Hash-gated AST extraction of seven active items; no game module execution."""
import json
import sys
from pathlib import Path

from preflight import PHASE, ROOT, load, sha

IDS = (1001, 1004, 1011, 1027, 1029, 1030, 1031)


def extract():
    pins = json.loads((PHASE / 'source_hashes.json').read_text())
    roles = {}
    for name, row in pins.items():
        path = ROOT / name
        if sha(path) != row['sha256']:
            raise ValueError('source changed: ' + name)
        roles[row['role']] = path
    literal = load('eq1_literal_reader', roles['literal-helper'])
    table, consts = literal.data_table(roles['active-equip'])
    attrs, attr_consts = literal.data_table(roles['3054e21d'])
    result = {}
    for item in IDS:
        proto = literal.expand(item, table, consts)
        if any(proto.get(n) for n in ('spell_active_id', 'spell_passive', 'summoner_spell', 'gtx_self', 'gtx_friend', 'match_class')):
            raise ValueError('item no longer stat-only')
        changes = []
        for attr in proto['attrs']:
            data = literal.expand(attr['id'], attrs, attr_consts)
            if attr.get('mutex') or data['attr_type'] != 'val' or data['attr_name'] not in ('atk_damage', 'max_health', 'phy_armor'):
                raise ValueError('unsupported attribute')
            changes.append(dict(id=attr['id'], name=data['attr_name'], field=data['attr_type'],
                                value=attr['value'] * data['py_arg']))
        result[str(item)] = dict(cost=proto['gold'], sell_ratio=proto['sell_gold'],
            type=proto['type'], sub_items=list(proto.get('sub_item', ())), attrs=changes)
    return dict(items=result, slots=6, active_blob_sha256='06e46222dd9b934866eb43294db1844dbf6654104f792ec4dfb5d3eaf55d8659')


def encoded():
    return (json.dumps(extract(), indent=2) + '\n').encode()


if __name__ == '__main__':
    target = PHASE / 'equipment-derived.json'
    if len(sys.argv) == 2 and sys.argv[1] == '--check':
        assert target.read_bytes() == encoded(), 'derived equipment data changed'
        print('PASS: seven active items reproduce')
    else:
        if target.exists():
            raise ValueError('refuse to overwrite derived evidence')
        target.write_bytes(encoded())
        print('Extracted seven active items')
