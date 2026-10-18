"""Read-only probe #2: hero-kill reward tables and constants in full."""
import ast
import importlib.util
import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location(
    'pregame_reader', OUT.parent / 'phase7c7-pre228-startup/extract_pregame_data.py')
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)

MANIFEST = json.loads((ROOT / 'recovered-client/original_manifest.json').read_text())['inputs']


def stem_of(virtual):
    rows = [(key.removesuffix('.bin'), row) for key, row in MANIFEST.items()
            if row['virtual_filename'].replace('\\', '/').endswith('/script/' + virtual)]
    assert len(rows) == 1, (virtual, len(rows))
    return rows[0][0]


def class_literals(virtual, class_name):
    source = (ROOT / 'recovered-client/original/py' / (stem_of(virtual) + '.py')).read_text(encoding='utf8')
    source = re.sub(r'(?<=\d)L\b', '', source)
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            return {item.targets[0].id: ast.literal_eval(item.value)
                    for item in node.body
                    if isinstance(item, ast.Assign) and isinstance(item.targets[0], ast.Name)
                    and isinstance(item.value, ast.Constant)}
    raise ValueError(('missing class', virtual, class_name))


print('EUnitType', json.dumps(class_literals('both/consts.py', 'EUnitType'), sort_keys=True))
consts = reader.Literals('both/consts.py')
for name in ('MAX_SHANGJIN', 'UNIT_MAX_LEVEL', 'MAX_ATK_SPEED'):
    try:
        print(name, consts.value(name))
    except Exception as exc:
        print(name, 'ERR', exc)

share = reader.table('ExpGoldShareProto')
print('== ExpGoldShareProto rows with unit_type 1 (hero)')
for key in sorted(share):
    row = share[key]
    if row.get('unit_type') == 1:
        print(' ', key, json.dumps(row, sort_keys=True))
print('== ExpGoldShareProto rows without hero_num')
for key in sorted(share):
    row = share[key]
    if 'hero_num' not in row:
        print(' ', key, json.dumps(row, sort_keys=True))

weight = reader.table('ExpKillWeightProto')
print('== ExpKillWeightProto', json.dumps(weight, sort_keys=True))

gold = reader.table('HeroKillGoldModifyProto')
print('== HeroKillGoldModifyProto')
for key in sorted(gold):
    print(' ', key, json.dumps(gold[key], sort_keys=True))

diff = reader.table('HeroLevelDiffExpProto')
print('== HeroLevelDiffExpProto around 0')
for key in (0, -1, 1, -2, 2):
    print(' ', key, diff.get(key))

exp = reader.table('ExpConfigProto')
print('== ExpConfigProto lv1..5 kill/reborn')
for lv in (1, 2, 3, 4, 5):
    row = exp[lv]
    print(' ', lv, {k: v for k, v in row.items() if 'kill_exp' in k or 'reborn' in k})
