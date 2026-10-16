"""Extract post-409 pre-228 startup data as AST literals; never import recovered game code."""
import ast
import importlib.util
import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location('phase7c6_extract', OUT.parent / 'phase7c6-startup-map-init/extract_startup_data.py')
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
expanded, arithmetic = previous.expanded, previous.arithmetic
MANIFEST = json.loads((ROOT / 'recovered-client/original_manifest.json').read_text())['inputs']


def source_row(suffix):
    rows = [(key.removesuffix('.bin'), row) for key, row in MANIFEST.items()
            if row['virtual_filename'].replace('\\', '/').endswith('/script/' + suffix)]
    assert len(rows) == 1, (suffix, len(rows))
    return rows[0]


class Literals(previous.Literals):
    def __init__(self, suffix):
        stem, _ = source_row(suffix)
        source = re.sub(r'(?<=\d)L\b', '', (ROOT / 'recovered-client/original/py' / (stem + '.py')).read_text(encoding='utf8'))
        self.nodes = {n.targets[0].id: n.value for n in ast.parse(source).body
                      if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
        self.stem = stem


def table(name):
    data = Literals('game_data/%s.py' % name).value()
    return {key: expanded(data, key) for key in data}


def template(proto, consts, consts3):
    defaults, codes = consts.value('ATTR_DICT'), consts.value('DUAL_NOTIFY_ATTR')
    level = proto.get('base_level', 0)
    attrs = dict(proto.get('attr', {}))
    attrs.update({k: arithmetic(v, level) if isinstance(v, ast.Lambda) else v
                  for k, v in proto.get('lambda', {}).items()})
    mods = {}
    for attr in consts3.value('PACK_NOT_HERO_MOD'):
        if attr not in attrs and attr + '_pct' not in attrs:
            continue
        default = (defaults.get(attr) or [0])[0]
        org = attrs.get(attr, default)
        calc = org * (1 + attrs.get(attr + '_pct', 0))
        maximum = defaults.get(attr)
        if maximum and len(maximum) > 1:
            calc = min(calc, maximum[1])
        org, calc = int(org * 1000), int(calc * 1000)
        mods[codes[attr]] = org if org == calc else [org, calc]
    mods[codes['max_res']] = attrs.get('max_res', 0)
    base = {2: int(attrs.get('max_health', 0) * 100), 7: 2, 10: proto['unit_type'], 8: proto.get('sub_type', 0),
            12: None, 17: 0, 18: 0, 6: {0: False, 1: 0}}
    return dict(base=base, mods=mods, summoner_spells=[])


if __name__ == '__main__':
    consts, consts3 = Literals('both/consts.py'), Literals('both/consts3.py')
    info = expanded(Literals('game_data/MapInfoProto.py').value(), 'pvp_5v5_match_pre_com')
    units = table('MapUnitProto')
    events = table('MapMonsterEventProto')
    boss_events = []
    for event_id in sorted(events):  # int-keyed protos iterate ascending at every table size >=128
        proto = events[event_id]
        if proto['event_name'] != info['event_name']:
            continue
        unit = units[proto['spawn_id']]
        if unit.get('sub_type') not in (51, 52):
            continue
        expire = proto['start_sec'] + info['combat_vx_time']
        boss_events.append(dict(event_id=event_id, spawn_id=proto['spawn_id'], sub_type=unit['sub_type'],
            special_type=unit.get('special_type'), start_sec=proto['start_sec'], expire=expire,
            next_spawn_time=0 + expire, countdown_sec=proto.get('countdown_sec'),
            immediate_countdown=bool(proto.get('countdown_sec')) and expire <= proto['countdown_sec']))
    helpers = [dict(source='MapBuildingBoom.LearnBoomSpell', unit_id=4086, faction=1),
               dict(source='MapBuildingBoom.LearnBoomSpell', unit_id=4099, faction=2),
               dict(source='RuleSystem.InitGameStart God_Id', unit_id=2085, faction=0)]
    for helper in helpers:
        proto = units[helper['unit_id']]
        helper.update(x=999, z=999, rotate_y=1, sub_type=proto['sub_type'], unit_type=proto['unit_type'],
                      default_immune_effect=proto.get('default_immune_effect'), atk1=proto.get('atk1'))
    data = dict(map_name='pvp_5v5_match_pre_com', event_name=info['event_name'],
        combat_vx_time=info['combat_vx_time'], combat_vx=info['combat_vx'], rule_id=info['rule_id'],
        quanshui_triggers=info['quanshui']['trigger_list'], quanshui_has_sfx='sfx' in info['quanshui'],
        map_spell_f1=info.get('map_spell_f1', []), map_spell_f2=info.get('map_spell_f2', []),
        send_gold_sec=info.get('send_gold_sec'), boss_events=boss_events, helper_units=helpers,
        unit_templates={str(h['unit_id']): template(units[h['unit_id']], consts, consts3) for h in helpers})
    (ROOT / 'server/combat_gateway/pregame_data.json').write_text(json.dumps(data, indent=2) + '\n')
    print(json.dumps({k: v for k, v in data.items() if k != 'unit_templates'}, indent=1))
