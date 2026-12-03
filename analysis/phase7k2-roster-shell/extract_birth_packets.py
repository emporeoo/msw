"""Derive pre-passive hero birth packets from pinned literals, never recovered execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys

from extract_roster import source_module, TARGET as ROSTER

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = HERE / 'birth_packets_sol1_v3.json'
PRODUCTION = ROOT / 'server/combat_gateway/roster_birth_data.json'
CONSTS3_SHA = 'b01e414af1ed20d99a04dd579b39e26eae18c5cd2cbb04055a7eb321448749eb'


def derive():
    source = source_module()
    roster = json.loads(ROSTER.read_text())
    heroes = source.table('game_data/HeroUnitProto.py')
    path, tier = source.view.resolve('both/consts3.py')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == CONSTS3_SHA
    pack_constants = source.lit.load_consts(path)
    pack = source.lit.literal(pack_constants['PACK_MOD'], pack_constants)
    source.text('both/consts.py')
    constants = source.lit.load_consts(source.resolve('both/consts.py')[0])
    codes = source.lit.literal(constants['DUAL_NOTIFY_ATTR'].args[0], constants)
    base_codes = source.lit.literal(constants['COMBAT_UNIT_MAP'].args[0], constants)
    defaults = source.lit.literal(constants['ATTR_DICT'], constants)
    templates = {}
    for hid, row in roster['heroes'].items():
        proto = heroes[int(hid)]
        attrs = dict(proto['attr'])
        assert not proto.get('lambda')
        if 'scale' not in attrs:
            attrs['scale'] = 1.0
        mods = {}
        for name in pack:
            if not attrs.get(name) and not attrs.get(name + '_pct'):
                continue
            default = (defaults.get(name) or [0])[0]
            org = default + attrs.get(name, 0)
            result = org * (1 + attrs.get(name + '_pct', 0))
            if defaults.get(name) and len(defaults[name]) > 1:
                result = min(result, defaults[name][1])
            raw, effective = int(org * 1000), int(result * 1000)
            mods[codes[name]] = raw if raw == effective else [raw, effective]
        # max_res is an unscaled attribute in PackModData, independent of current resource.
        mods[codes['max_res']] = row['attr']['org'].get('max_res', 0) * (1 + row['attr']['pct'].get('max_res', 0))
        init = row['initial']
        base = dict(health=int(init['health'] * 100), stat=2, type=row['unit_type'],
                    sub_type=proto.get('sub_type', 0), blood_type=None, tile_id=0,
                    origin_tile_id=0, ai_data={0: False, 1: 0},
                    lv=init['level'], exp=init['exp'], mana=init['mana'],
                    resource=init['resource'] if init['resource'] else 0, gold=init['gold'], tg=init['gold'],
                    fake_dead=False, is_show_proto_name=False, can_reborn=True)
        templates[hid] = dict(base={base_codes[name]: value for name, value in base.items()},
                              mods=mods, summoner_spells=list(proto.get('recom_summoner', ())))
    bodies = {}
    for virtual, names in {
        'gcore/entities/combat_unit.py': ('PackBaseData',),
        'gcore/components/mod_comp.py': ('PackModData', 'modInitAttrFromProto'),
        'gcore/components/unit_comp.py': ('unitInitForBase', 'unitInitForBorn'),
        'gcore/components/ai_comp.py': ('PackData_AI',),
        'gcore/notifys/unit_notify.py': ('PackParms',),
    }.items():
        value = source.text(virtual)
        lines = value.splitlines()
        bodies[virtual] = {node.name: hashlib.sha256('\n'.join(lines[node.lineno - 1:node.end_lineno]).encode()).hexdigest()
                           for node in ast.walk(ast.parse(source.parsable(value)))
                           if isinstance(node, ast.FunctionDef) and node.name in names}
        assert set(bodies[virtual]) == set(names)
    return dict(classification='CONFIRMED source pre-passive birth packing; no live roster exposure',
                unit_templates=templates, source_pins=source.PINS, functions=bodies,
                consts3=dict(path=path.relative_to(ROOT).as_posix(), tier=tier, sha256=CONSTS3_SHA),
                roster_sha256=hashlib.sha256(ROSTER.read_bytes()).hexdigest(),
                boundary='Neutral root-tile birth before AI/passives; recommended summoner metadata only')


if __name__ == '__main__':
    value = derive()
    encoded = (json.dumps(value, indent=1) + '\n').encode()
    runtime = (json.dumps(dict(unit_templates=value['unit_templates']), indent=1) + '\n').encode()
    if '--check' in sys.argv:
        assert TARGET.read_bytes() == encoded and PRODUCTION.read_bytes() == runtime
    else:
        with TARGET.open('xb') as stream:
            stream.write(encoded)
        PRODUCTION.write_bytes(runtime)
    print('All91 pre-passive birth packet templates match pinned source')
