"""Read reward protos as AST literals, never as executable recovered code."""
import ast
import hashlib
import json
from pathlib import Path

from extract_tower_data import PY, ROOT, expand, literal, load_consts, unit_table

OUT = ROOT / 'server/combat_gateway/tower_reward_data.json'
SOURCES = ('074a038d.py', '8f9ea8a0.py', '6832c884.py', '7d99c710.py',
           '6ebe9923.py', '7d81771c.py', 'eeeec4e9.py', '2268c82d.py')


def extract():
    path = PY / '074a038d.py'
    consts = load_consts(path)
    tree = ast.parse(path.read_text(encoding='utf-8'))
    node = next(n.value for n in tree.body if isinstance(n, ast.Assign)
                and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'DataList')
    table = {literal(k, consts): v for k, v in zip(node.keys, node.values)}
    units, unit_consts = unit_table()
    towers = json.loads((ROOT / 'server/combat_gateway/tower_data.json').read_text(encoding='utf-8'))
    rows = {}
    for uid in towers['towers']:
        proto = expand(int(uid), table, consts)
        unit = expand(int(uid), units, unit_consts)
        if 'exp_formula' in unit:
            raise ValueError('new EXP formula requires source review')
        rows[uid] = {k: proto[k] for k in ('assist_gold', 'share_gold')}
        rows[uid]['exp'] = 0
    return dict(towers=rows, nearby_distance=80, opcode=462,
                sources={str((PY / name).relative_to(ROOT)).replace('\\', '/'):
                         hashlib.sha256((PY / name).read_bytes()).hexdigest() for name in SOURCES})


if __name__ == '__main__':
    data = (json.dumps(extract(), indent=2, sort_keys=True) + '\n').encode('utf-8')
    if OUT.exists():
        if OUT.read_bytes() != data:
            raise SystemExit('reward data differs; review required')
        print('reward data reproduced byte-identically')
    else:
        OUT.write_bytes(data)
        print('extracted', len(extract()['towers']), 'tower reward rows')
