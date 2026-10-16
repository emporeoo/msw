"""Read startup tables as data without importing recovered game modules."""
import ast
import json
import math
import operator
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
EVIDENCE = json.loads((OUT / 'source_evidence.json').read_text())


class Literals:
    def __init__(self, suffix):
        row = next(r for r in EVIDENCE if r['virtual_filename'].replace('\\', '/').endswith('/' + suffix))
        path = ROOT / row['source_path']
        source = re.sub(r'(?<=\d)L\b', '', path.read_text(encoding='utf8'))
        self.nodes = {n.targets[0].id: n.value for n in ast.parse(source).body
                      if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}

    def read(self, node):
        if isinstance(node, ast.Name): return self.read(self.nodes[node.id])
        if isinstance(node, ast.Dict): return {self.read(k): self.read(v) for k, v in zip(node.keys, node.values)}
        if isinstance(node, (ast.Tuple, ast.List)): return [self.read(n) for n in node.elts]
        if isinstance(node, ast.Lambda): return node
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'DualMap':
            return self.read(node.args[0])
        return ast.literal_eval(node)

    def value(self, name='DataList'): return self.read(self.nodes[name])


def expanded(data, key):
    value = data[key]
    if isinstance(value, dict): return value.copy()
    result = expanded(data, value[0]) if len(value) in (1, 3) else {}
    if len(value) > 1: result.update(zip(value[-2], value[-1]))
    return result


def arithmetic(node, level):
    if isinstance(node, ast.Lambda): return arithmetic(node.body, level)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float): return node.value
    if isinstance(node, ast.Name) and node.id == 'level': return level
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub): return -arithmetic(node.operand, level)
    operations = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
                  ast.Div: lambda a, b: a // b if type(a) is type(b) is int else a / b,
                  ast.FloorDiv: operator.floordiv}
    if isinstance(node, ast.BinOp) and type(node.op) in operations:
        return operations[type(node.op)](arithmetic(node.left, level), arithmetic(node.right, level))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ('int', 'float', 'min', 'max'):
        return {'int': int, 'float': float, 'min': min, 'max': max}[node.func.id](
            *(arithmetic(n, level) for n in node.args))
    raise ValueError('unsupported startup formula: ' + ast.dump(node))


if __name__ == '__main__':
    consts = Literals('both/consts.py')
    consts3 = Literals('both/consts3.py')
    defaults, codes = consts.value('ATTR_DICT'), consts.value('DUAL_NOTIFY_ATTR')
    heroes = Literals('game_data/HeroUnitProto.py').value()
    map_units = Literals('game_data/MapUnitProto.py').value()
    buildings = Literals('map_data/5v5_marvel/building.py').value()
    info = expanded(Literals('game_data/MapInfoProto.py').value(), 'pvp_5v5_match_pre_com')
    scn = expanded(Literals('game_data/MapScnProto.py').value(), info['scn_id'])
    salary = expanded(Literals('game_data/MapSalaryProto.py').value(), 1)['init_val']
    templates = {}
    ids = [1001, 1002, 1004, 1018, 1013] + sorted({p['unit_id'] for p in buildings})
    for unit_id in ids:
        hero = unit_id < 2000
        proto = expanded(heroes if hero else map_units, unit_id)
        level = 1 if hero else proto.get('base_level', 0)
        attrs = dict(proto.get('attr', {}))
        born_mana = attrs.get('max_mana', 0)
        attrs.update({k: arithmetic(v, level) if isinstance(v, ast.Lambda) else v
                      for k, v in proto.get('lambda', {}).items()})
        pack_mod = consts3.value('PACK_MOD' if hero else 'PACK_NOT_HERO_MOD')
        mods = {}
        for attr in pack_mod:
            if attr not in attrs and attr + '_pct' not in attrs: continue
            default = (defaults.get(attr) or [0])[0]
            org = attrs.get(attr, default)
            calc = org * (1 + attrs.get(attr + '_pct', 0))
            maximum = defaults.get(attr)
            if maximum and len(maximum) > 1: calc = min(calc, maximum[1])
            org, calc = int(org * 1000), int(calc * 1000)
            mods[codes[attr]] = org if org == calc else [org, calc]
        mods[codes['max_res']] = attrs.get('max_res', 0)
        base = {2: int(attrs.get('max_health', 0) * 100), 7: 2,
                10: proto['unit_type'], 8: proto.get('sub_type', 0), 12: None,
                17: 0, 18: 0, 6: {0: False, 1: 0}}
        if hero:
            base.update({0: 1, 1: 0, 3: born_mana,
                         13: attrs.get('max_res', 0) if proto.get('res_type') == 2 else 0,
                         4: salary, 5: salary, 9: False, 15: False, 19: True})
        templates[unit_id] = dict(base=base, mods=mods,
            summoner_spells=proto.get('recom_summoner', []) if hero else [])
    grass_table = Literals('game_data/GrassProto.py').value()
    scene_id = scn['scn_path'].split('/', 3)[-1][:-4]
    grasses = []
    for key in grass_table:
        proto = expanded(grass_table, key)
        if proto['scn_id'] == scene_id:
            grasses.append(dict(guid=int(key.split('_')[-1]), proto_id=key, position=proto['position']))
    grasses.sort(key=lambda g: g['guid'])
    data = dict(map_name='pvp_5v5_match_pre_com', born=info['born'], unit_templates=templates,
                buildings=buildings, grasses=grasses)
    (ROOT / 'server/combat_gateway/startup_data.json').write_text(json.dumps(data, indent=2) + '\n')
    positions = [dict(position=i + 1, faction=1 if i < 5 else 2,
                      x=p[0], z=p[2], yaw_degrees=p[1], yaw_radians=-math.radians(p[1]))
                 for i, p in enumerate(info['born'])]
    (OUT / 'spawn_positions.json').write_text(json.dumps(dict(source='installed MapInfoProto born[position-1]',
                                                             positions=positions), indent=2) + '\n')
    print('Extracted', len(templates), 'unit templates,', len(buildings), 'buildings,', len(grasses), 'system grasses')
