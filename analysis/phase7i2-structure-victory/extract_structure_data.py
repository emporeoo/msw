"""Hash-gated AST/data extraction; recovered Python is never imported or executed."""
import json
from pathlib import Path
import sys

PHASE = Path(__file__).resolve().parent
ROOT = PHASE.parents[1]
sys.path.insert(0, str(PHASE))
from preflight import module, sha


def extract():
    pins = json.loads((PHASE / 'source_hashes.json').read_text())
    for name, expected in pins.items():
        if sha(ROOT / name) != expected:
            raise ValueError('source/helper pin changed: ' + name)
    literal = module('structure_literals', ROOT / 'analysis/phase7i1-tower-combat/extract_tower_data.py')

    def row(file, key):
        table, consts = literal.data_table(file)
        return {k: v for k, v in literal.expand(key, table, consts).items()
                if not k.startswith('_') and k not in ('name', 'show_name', 'tips')}

    lifecycle = json.loads((ROOT / 'server/combat_gateway/lifecycle_data.json').read_text())
    startup = json.loads((ROOT / 'server/combat_gateway/startup_data.json').read_text())
    buildings, spells = {}, {}
    for b in lifecycle['buildings']:
        if b['sub_type'] not in (61, 64):
            continue
        unit = row('8f9ea8a0.py', b['unit_id'])
        buildings[str(b['unit_id'])] = dict(unit_id=b['unit_id'], base_level=0,
            attr=unit['attr'], attr_lambda=unit['lambda'], atk1=unit['atk1'],
            bd_damage_reduce=unit.get('bd_damage_reduce', 0),
            sub_type=b['sub_type'], passive_buffs=[],
            default_immune_effect=unit['default_immune_effect'])
        spells[str(unit['atk1'])] = row('480f4d08.py', unit['atk1'])
    buffs = {}
    for key in (100036, 100161, 100162):
        buffs[str(key)] = row('8b1f8dec.py', key)
    buffs['2051101'] = row('7f32f5ca.py', 2051101)
    return dict(buildings=buildings, spells=spells, buffs=buffs,
        map_spell=row('0efc1434.py', 10016),
        map_spell_attr=row('3054e21d.py', 1056),
        immune_templates={str(k): row('a3598319.py', k) for k in (102, 104)},
        placements=[dict(guid=21+i, map_id=p['id'], faction=p['faction'],
            unit_id=p['unit_id'], pre_die_guids=[21+next(j for j,q in enumerate(startup['buildings'])
                if q['id']==dep) for dep in p.get('pre_die_list', [])],
            all_pre_die=bool(p.get('all_pre_die', False)))
            for i,p in enumerate(startup['buildings'])],
        heal=dict(health_factor=0.1, mana_factor=0.1, check_ms=200, period_ms=500,
                  triggers=[[-500,-500,70,1],[500,500,70,2]]),
        source_hashes=pins)


if __name__ == '__main__':
    target = ROOT / 'server/combat_gateway/structure_data.json'
    target.write_text(json.dumps(extract(), indent=2) + '\n', encoding='utf-8')
    print('extracted', target.name)
