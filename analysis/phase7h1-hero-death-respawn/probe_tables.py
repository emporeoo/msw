"""Read-only probe of the recovered tables Phase 7H-1 needs (no game code executed).

Uses only the project's constrained AST literal reader.
"""
import importlib.util
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location(
    'pregame_reader', OUT.parent / 'phase7c7-pre228-startup/extract_pregame_data.py')
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)

MAP_NAME = 'pvp_5v5_match_pre_com'


def dump(name, keys=None):
    data = reader.table(name)
    print('==', name, 'size', len(data))
    if keys is None:
        keys = sorted(data)[:3]
    for key in keys:
        print(' ', key, json.dumps(data[key], sort_keys=True, default=str))
    return data


exp = dump('ExpConfigProto', [1, 2, 3, 18])
dump('HeroKillGoldModifyProto')
dump('ExpKillWeightProto')
dump('ExpGoldShareProto')
dump('HeroLevelDiffExpProto')

rules = reader.table('MapRuleProto')
info = reader.table('MapInfoProto')[MAP_NAME]
rule = rules[info['rule_id']]
print('== MapRuleProto', info['rule_id'])
print(' keys', sorted(rule))
for key in sorted(rule):
    if 'reborn' in key or 'init_lv' in key or 'salary' in key:
        print(' ', key, rule[key])
print('== MapInfoProto', MAP_NAME, 'combat_vx', info['combat_vx'], 'vx_time', info['combat_vx_time'])
