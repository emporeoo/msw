"""Restricted-literal extraction of the Phase 7I-1 tower data.

Reads recovered client data modules as *text* through ``ast`` only. No recovered module
is imported and no ``eval`` runs on recovered code; lambdas are recognised structurally
and only the arithmetic shapes this phase needs (``a + b * int(level / 2)`` and constants
inside the tower attack protos) are evaluated by our own code.

Output: ``server/combat_gateway/tower_data.json`` (project-owned, regenerable).
"""
import ast
import hashlib
import re
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = ROOT / 'recovered-client/original/py'
OUT = ROOT / 'server/combat_gateway/tower_data.json'

BUILDING_TOWER_SUBTYPES = (631, 632, 633)
# Every tower subtype (631/632/633) on the map is extracted: 7I-1 targets and fires from
# tier 1 but destruction and reception must stay correct for every tower the match has.
TOWER_SUBTYPES = (631, 632, 633)


def read_source_text(path):
    """Read a recovered Python-2 source as text.

    Some recovered modules still contain Python-2-only literals (a trailing ``L``). Those
    are normalised to their Python-3 spelling before parsing; nothing is executed.
    """
    text = Path(path).read_text(encoding='utf-8')
    return re.sub(r'\b(\d+)L\b', r'\1', text)


def load_consts(path):
    """Map ``__CONST__n`` names to their literal AST values from one data module."""
    tree = ast.parse(read_source_text(path))
    values = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if isinstance(target, ast.Name):
            values[target.id] = node.value
    return values


def resolve(node, consts, depth=0):
    """Resolve a const reference chain to a literal AST node."""
    if depth > 40:
        raise ValueError('const chain too deep')
    if isinstance(node, ast.Name) and node.id in consts:
        return resolve(consts[node.id], consts, depth + 1)
    return node


def literal(node, consts):
    """Convert a literal AST node (through const references) to Python data."""
    node = resolve(node, consts)
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Tuple):
        return tuple(literal(item, consts) for item in node.elts)
    if isinstance(node, ast.List):
        return [literal(item, consts) for item in node.elts]
    if isinstance(node, ast.Dict):
        return {literal(k, consts): literal(v, consts) for k, v in zip(node.keys, node.values)}
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -literal(node.operand, consts)
    if isinstance(node, ast.Name):
        return {'lambda_ref': node.id}
    if isinstance(node, ast.Lambda):
        return {'lambda': ast.unparse(node)}
    raise ValueError('unsupported literal: ' + ast.dump(node))


def resolve_name(base_id, consts):
    """Follow ``__CONST__n`` aliases to the concrete table key (an int or a tuple id)."""
    seen = 0
    while isinstance(base_id, str) and base_id in consts:
        node = resolve(consts[base_id], consts)
        if not isinstance(node, ast.Constant):
            raise ValueError('non-literal table key: ' + base_id)
        base_id = node.value
        seen += 1
        if seen > 20:
            raise ValueError('alias chain too deep')
    return base_id


def literal_name(base_id, consts):
    value = resolve_name(base_id, consts)
    if isinstance(value, tuple):
        return list(value)
    return value


def expand(base_id, table, consts, depth=0):
    """Resolve one proto through inheritance.

    Two row shapes occur in the recovered data: ``(head, names, body)`` where ``head`` is
    a parent id or a full field dict and ``names`` lists the fields ``body`` supplies, and
    ``(parent_id, body)`` where the parent's own field layout is reused verbatim.
    """
    if depth > 20:
        raise ValueError('inheritance too deep')
    key = resolve_name(base_id, consts)
    # Review repair: a row may be a ``__CONST__`` alias of its tuple, and a one-element
    # tuple ``(parent,)`` inherits its parent verbatim (``2051101``, ``20511201``).
    row = resolve(table[key], consts)
    if isinstance(row, ast.Tuple) and len(row.elts) == 1:
        parent_value = literal(row.elts[0], consts)
        if not (isinstance(parent_value, int) and parent_value in table):
            raise ValueError('one-element row without a parent: %r' % (base_id,))
        proto = expand(parent_value, table, consts, depth + 1)
        proto['_base_id'] = parent_value
        proto['_id'] = key
        return proto
    if not isinstance(row, ast.Tuple) or len(row.elts) not in (2, 3):
        raise ValueError('unexpected proto row shape for %r' % (base_id,))
    if len(row.elts) == 2:
        parent, body = row.elts
        parent_value = literal(parent, consts)
        if isinstance(parent_value, int) and parent_value in table:
            proto = expand(parent_value, table, consts, depth + 1)
            proto['_base_id'] = parent_value
            names = proto['_names']
        elif isinstance(parent_value, tuple) and all(isinstance(n, str) for n in parent_value):
            # Inline field layout: a base-less proto that names every field it supplies.
            proto = {}
            names = parent_value
        else:
            raise ValueError('two-element row without a usable field layout: %r' % (base_id,))
        body_value = literal(body, consts)
    else:
        head, names_node, body = row.elts
        proto = {}
        head_value = literal(head, consts)
        if isinstance(head_value, int) and head_value in table:
            inherited = expand(head_value, table, consts, depth + 1)
            inherited.pop('_names', None)
            proto.update(inherited)
            proto['_base_id'] = head_value
        elif isinstance(head_value, tuple):
            for item in head_value:
                if isinstance(item, dict):
                    proto.update(item)
        names = literal(names_node, consts)
        body_value = literal(body, consts)
    if not isinstance(names, tuple) or not isinstance(body_value, tuple):
        raise ValueError('unsupported proto body shape for %r' % (base_id,))
    if len(names) != len(body_value):
        raise ValueError('field/value length mismatch for %r' % (base_id,))
    for name, value in zip(names, body_value):
        if not isinstance(name, str):
            raise ValueError('non-string field name for %r' % (base_id,))
        proto[name] = value
    proto['_names'] = names
    proto['_id'] = key
    return proto

def unit_table():
    consts = load_consts(PY / '8f9ea8a0.py')
    tree = ast.parse((PY / '8f9ea8a0.py').read_text(encoding='utf-8'))
    listing = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == 'DataList' and isinstance(node.value, ast.Dict):
                listing = node.value
    if listing is None:
        raise ValueError('MapUnitProto DataList not found')
    table = {}
    for key, value in zip(listing.keys, listing.values):
        table[literal(key, consts)] = value
    return table, consts


def spell_table():
    consts = load_consts(PY / '480f4d08.py')
    tree = ast.parse((PY / '480f4d08.py').read_text(encoding='utf-8'))
    listing = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id == 'DataList' and isinstance(node.value, ast.Dict):
                listing = node.value
    if listing is None:
        raise ValueError('MapUnitSpellProto DataList not found')
    table = {}
    for key, value in zip(listing.keys, listing.values):
        table[literal(key, consts)] = value
    return table, consts


def data_table(module):
    """Generic ``DataList`` reader for one recovered data module (review repair)."""
    consts = load_consts(PY / module)
    tree = ast.parse(read_source_text(PY / module))
    for node in tree.body:
        if (isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == 'DataList' and isinstance(node.value, ast.Dict)):
            return {literal(k, consts): v for k, v in zip(node.value.keys, node.value.values)}, consts
    raise ValueError('DataList not found in ' + module)


def attr_defaults(names):
    """``both.consts.ATTR_DICT`` defaults: ``modInitAttrFromProto`` adds an ``org`` attr to it."""
    tree = ast.parse(read_source_text(ROOT / 'recovered-client/runtime-3.23.1327/d52f40e4/consts.py'))
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'ATTR_DICT'):
            table = {k.value: v for k, v in zip(node.value.keys, node.value.values)}
            out = {}
            for name in names:
                value = table[name]
                out[name] = (value.elts[0].value if isinstance(value, ast.Tuple) else 0)
            return out
    raise ValueError('ATTR_DICT not found')


def buff_rows(buff_ids, attr_table, attr_consts):
    """Resolved tower buffs: stack limits and ``attr`` modifiers with their attr type."""
    buffs, consts = data_table('7f32f5ca.py')
    out = {}
    for buff_id in buff_ids:
        proto = expand(buff_id, buffs, consts)
        attrs = []
        for row in proto.get('attr', ()) or ():
            attr = expand(row['id'], attr_table, attr_consts)
            attrs.append(dict(id=row['id'], value=row['value'], attr_name=attr['attr_name'],
                              attr_type=attr.get('attr_type')))
        out[str(buff_id)] = dict(buff_id=buff_id, max_amount=proto.get('max_amount', 1),
                                 max_duration=proto.get('max_duration', 0), attr=attrs,
                                 amount_timer_type=proto.get('amount_timer_type'))
    return out


def consts2():
    values = load_consts(ROOT / 'recovered-client/runtime-3.23.1327/cf552240/consts2.py')
    out = {}
    for name in ('RESIST_COEF', 'YARD_TO_METER'):
        node = resolve(values[name], values)
        out[name] = literal(node, values)
    return out


def consts1():
    """``both/consts.py``: top-level scalars and the enum classes this phase reads."""
    tree = ast.parse(read_source_text(ROOT / 'recovered-client/runtime-3.23.1327/d52f40e4/consts.py'))
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if (isinstance(target, ast.Name) and target.id == 'MAX_ATK_SPEED'
                    and isinstance(node.value, ast.Constant)):
                out['MAX_ATK_SPEED'] = node.value.value
        elif isinstance(node, ast.ClassDef) and node.name in (
                'EDamageType', 'EDamageSubType', 'EUnitType', 'EUnitSubtype',
                'EDamageEnhanceType', 'EBulletData', 'EExplodeType'):
            fields = {}
            for item in node.body:
                if isinstance(item, ast.Assign) and len(item.targets) == 1:
                    name = item.targets[0]
                    if isinstance(name, ast.Name) and isinstance(item.value, ast.Constant):
                        fields[name.id] = item.value.value
            out[node.name] = fields
    return out


def building_table():
    """``map_data/5v5_marvel/building.py`` placements for this map (a list of protos)."""
    values = load_consts(PY / 'dd27448d.py')
    tree = ast.parse(read_source_text(PY / 'dd27448d.py'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id == 'DataList' \
                    and isinstance(node.value, ast.List):
                rows = literal(node.value, values)
                if rows and isinstance(rows[0], dict) and 'unit_id' in rows[0]:
                    return rows
    raise ValueError('building table not found')


def main():
    units, unit_consts = unit_table()
    spells, spell_consts = spell_table()
    # The map's own building table decides which unit ids are towers.
    building_protos = building_table()
    tower_ids = []
    for row in building_protos:
        if row['unit_id'] not in units:
            continue
        try:
            proto = expand(row['unit_id'], units, unit_consts)
        except ValueError:
            continue  # a non-tower row this phase never reads
        if proto.get('sub_type') in TOWER_SUBTYPES:
            tower_ids.append(row['unit_id'])
    tower_ids = sorted(set(tower_ids))
    towers = {}
    for unit_id in tower_ids:
        proto = expand(unit_id, units, unit_consts)
        spells_learned = [s for s in proto.get('spells', ()) if isinstance(s, int)]
        attack_spell = proto.get('atk1')
        towers[str(unit_id)] = dict(
            unit_id=unit_id,
            sub_type=proto.get('sub_type'),
            unit_type=proto.get('unit_type'),
            attr=proto.get('attr', {}),
            attr_lambda={k: v for k, v in proto.get('lambda', {}).items()},
            bd_damage_reduce=proto.get('bd_damage_reduce', 0.0),
            base_level=proto.get('base_level', 0),
            atk1=attack_spell,
            spells=spells_learned,
            waypoint_id=proto.get('waypoint_id'),
            sight=proto.get('sight'),
            radius=proto.get('radius'),
            model_radius=proto.get('model_radius'),
            attack_sight=proto.get('attack_sight'),
        )
    spell_rows = {}
    for spell_id in sorted({row['atk1'] for row in towers.values() if row['atk1']}):
        proto = expand(spell_id, spells, spell_consts)
        spell_rows[str(spell_id)] = dict(
            spell_id=spell_id,
            damage=proto['damage'],
            shape=proto['shape'],
            user_defined=proto['user_defined'],
            buff_id=proto.get('buff_id'),
            name=proto.get('name'),
            # Review repair: ``spell_type`` decides ``is_normal_attack`` (ON_ATK_DAMAGE and
            # so ``_AddtionDamage``), and the source carries the guided-bullet ``missile``.
            spell_type=proto.get('spell_type'),
            missile=proto.get('missile'),
        )
    # Review repair: the tower's passive ``common_add_buff`` spells (``SpellStart`` adds
    # every ``buff_id`` to the tower itself) and the attack spell's stack buff.
    attr_table, attr_consts = data_table('3054e21d.py')
    passive_buffs = {}
    for unit_id, row in towers.items():
        passives = []
        for spell_id in row['spells']:
            proto = expand(spell_id, spells, spell_consts)
            if proto.get('code') == 'common_add_buff' and not proto.get('active', False):
                passives.append(dict(spell_id=spell_id, buff_id=list(proto.get('buff_id') or ()),
                                     name=proto.get('name')))
        row['passive_buffs'] = passives
        for passive in passives:
            passive_buffs.update({b: None for b in passive['buff_id']})
    stack_buffs = {rows['buff_id'][0] for rows in spell_rows.values()}
    buffs = buff_rows(sorted(set(passive_buffs) | stack_buffs), attr_table, attr_consts)
    data = dict(
        origin=dict(unit_module='recovered-client/original/py/8f9ea8a0.py',
                    spell_module='recovered-client/original/py/480f4d08.py',
                    unit_module_sha256=hashlib.sha256((PY / '8f9ea8a0.py').read_bytes()).hexdigest(),
                    spell_module_sha256=hashlib.sha256((PY / '480f4d08.py').read_bytes()).hexdigest(),
                    reader='restricted ast literal + structural lambda recognition'),
        constants=dict(
            HERO_RADIUS=7, DEFAULT_PRIORITY=20, ACTIVATE_NEED_TIME=350,
            ST_INACTIVE=0, ST_ACTIVATING=1, ST_FIRE=2,
            SELECT_SOLDIER_PRIORITY={'33': 11, '43': 10, '44': 9, '41': 8, '42': 8},
            DAMAGE_PROTO_INDEX={'42': 0, '41': 1, '44': 2, '43': 3, '33': 3,
                                'HERO': 4, '8': 4, '34': 4},
            **consts2(), **consts1()),
        towers=towers,
        spells=spell_rows,
        buffs=buffs,
        attr_defaults=attr_defaults(('pene_phy_percent', 'damage_reduce', 'real_damage_reduce')),
        buff_module='recovered-client/original/py/7f32f5ca.py',
        buff_module_sha256=hashlib.sha256((PY / '7f32f5ca.py').read_bytes()).hexdigest(),
        attr_module='recovered-client/original/py/3054e21d.py',
        attr_module_sha256=hashlib.sha256((PY / '3054e21d.py').read_bytes()).hexdigest(),
    )
    OUT.write_text(json.dumps(data, indent=2) + '\n')
    print(json.dumps({k: v['atk1'] for k, v in towers.items()}, indent=2))
    print('wrote', OUT.relative_to(ROOT), OUT.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
