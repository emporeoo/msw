"""Extract mapper prerequisites as literals without importing recovered game code."""
import importlib.util
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
spec = importlib.util.spec_from_file_location('pregame_literals', OUT.parent / 'phase7c7-pre228-startup/extract_pregame_data.py')
tables = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tables)


if __name__ == '__main__':
    units = tables.table('MapUnitProto')
    placements = json.loads((ROOT / 'server/combat_gateway/startup_data.json').read_text())['buildings']
    buildings = []
    for i, placement in enumerate(placements):
        proto = units[placement['unit_id']]
        faction = placement['faction']
        door = proto.get('sub_type') in (65, 68)
        row = dict(id=21+i, faction=faction, x=float(placement['pos'][0]), z=float(placement['pos'][2]),
                   o=-placement.get('facing', 0)*3.141592653589793/180, radius=proto.get('radius', 3),
                   model_radius=proto.get('model_radius', proto.get('radius', 3)),
                   obstacle_class=(12 if faction==1 else 13) if door else (10 if faction==1 else 11),
                   unobstructed_sight=False, tile_id=0)
        if 'radius2' in proto:
            row.update(radius2=proto['radius2'], model_radius2=proto['radius2'], shape='obb')
        else:
            row['shape'] = 'circle'
        buildings.append(dict(unit_id=placement['unit_id'], sub_type=proto.get('sub_type'), mapper=row))
    (OUT / 'mapper_buildings.json').write_text(json.dumps(buildings, indent=2) + '\n')
    buffs = tables.table('HeroBuffProto')
    (OUT / 'fountain_layers.json').write_text(json.dumps(dict(
        buff100044=buffs[100044], buff100045=buffs[100045],
        transitions=[dict(elapsed_ms=1000, layer=3, key='in_quanshui'),
                     dict(elapsed_ms=7000, layer=0, key='in_quanshui')]), indent=2) + '\n')
    print('Extracted', len(buildings), 'building mapper records and two intro buff literals')
