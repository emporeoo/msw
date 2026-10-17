"""Read selected combat tables through the accepted restricted AST reader."""
import hashlib
import importlib.util
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location('bounded_reader',
    OUT.parent / 'phase7c7-pre228-startup/extract_pregame_data.py')
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


def derive():
    for name, row in json.loads((OUT / 'source_hashes.json').read_text()).items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == row['sha256'], name
    hero = reader.table('HeroUnitProto')[1001]
    spell = reader.table('csSpellProto')[100101]
    target = reader.table('MapUnitProto')[4039]
    model = next(row for row in reader.Literals('game_data/AnimSkDataProto.py').value()
                 if row['id'] == 1100101)
    anims = {row['name']: {event[1]: event[2] for event in row['events']}
             for row in model['anims'] if row['name'] in ('attack1', 'attack2', 'attack3')}
    attrs = hero['attr']
    defaults = reader.Literals('both/consts.py').value('ATTR_DICT')
    names = ('atk_damage_ratio', 'phy_damage_ratio', 'all_damage_ratio', 'pene_phy',
             'pene_phy_percent', 'pene_extra_phy_percent', 'crit', 'atk_vamp',
             'damage_reduce', 'atk_damage_reduce', 'phy_damage_reduce', 'atk_block',
             'phy_damage_enhance', 'all_damage_enhance')
    selected_defaults = {name: (defaults[name] or [0])[0] for name in names}
    speed = attrs['atk_speed'] * (1 + attrs['atk_speed_pct'])
    power = reader.arithmetic(spell['damage'][0]['self_bonus'][0]['power'], 1)
    startup = json.loads((ROOT / 'server/combat_gateway/startup_data.json').read_text())
    units, heroes = reader.table('MapUnitProto'), reader.table('HeroUnitProto')
    catalog = [(heroes if int(key) < 2000 else units)[int(key)] for key in startup['unit_templates']]
    catalog_radius = max(proto.get('model_radius', proto.get('radius', 3)) for proto in catalog)
    data = dict(hero_id=1001, level=1, faction=1, model_id=hero['model_id'],
        spell_id=hero['atk1'], spell_type=spell['spell_type'], atk_type=hero['atk_type'],
        attack_damage=attrs['atk_damage'], attack_speed=speed, distance=spell['distance'],
        damage_type=spell['damage'][0]['type'], bonus_source=spell['damage'][0]['self_bonus'][0]['source'],
        power=power, animations=anims, hit_fx_count=len(spell['hit_sfx']),
        model_radius=target['model_radius'], armor=reader.arithmetic(target['lambda']['phy_armor'], 0),
        defaults=selected_defaults, secondary_exclusion_radius=spell['distance'] + catalog_radius)
    assert (data['attack_damage'], data['armor'], data['power']) == (100, 0, 1)
    return data


if __name__ == '__main__':
    data = derive()
    (ROOT / 'server/combat_gateway/basic_attack_data.json').write_text(json.dumps(data, indent=2) + '\n')
    print(json.dumps(data, indent=2))
