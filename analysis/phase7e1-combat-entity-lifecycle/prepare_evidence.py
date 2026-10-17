"""Extract bounded lifecycle data as literals, never execute recovered game code."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location('literal_tables', OUT.parent / 'phase7c7-pre228-startup/extract_pregame_data.py')
tables = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tables)


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf8')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    from server.combat_gateway.building_lifecycle import match_placements, tower_cure_positions
    sources = {}
    for suffix in ('gcore/components/unit_comp.py', 'gcore/components/model_comp.py',
                   'gcore/systems/building_system.py', 'gcore/systems/unit_system.py',
                   'gcore/notifys/unit_notify.py', 'gcore/bases/notify_manager.py',
                   'gcore/bases/notify.py', 'gcore/entities/combat_unit_mgr.py', 'both/guid_mgr.py',
                   'both/opcode.py', 'both/yield_mgr.py',
                   'gcore/action/unit_action.py', 'gvisual/visuals/unit_visual.py', 'game_data/MapUnitProto.py',
                   'game_data/map_data/5v5_marvel/building.py', 'both/consts.py', 'both/consts3.py'):
        stem, row = tables.source_row(suffix)
        path = Path('recovered-client/original/py') / (stem + '.py')
        sources[path.as_posix()] = dict(virtual_filename=row['virtual_filename'], sha256=digest(ROOT / path))
    save(OUT / 'source_hashes.json', sources)
    catalog = json.loads((OUT.parent / 'phase7c9-collision-replication/mapper_buildings.json').read_text())
    startup = json.loads((ROOT / 'server/combat_gateway/startup_data.json').read_text())
    placements = startup['buildings']
    units = tables.table('MapUnitProto')
    rows = []
    for building, placement in match_placements(catalog, placements):
        proto = units[building['unit_id']]
        if proto['sub_type'] != building['sub_type']:
            raise ValueError('catalog subtype mismatch')
        m = dict(building['mapper'])
        m.update(sight_day=proto.get('sight', 0), sight_night=proto.get('sight', 0))
        rows.append(dict(unit_id=building['unit_id'], sub_type=building['sub_type'],
                         map_id=placement['id'], mapper=m, tower_spell=proto.get('atk1')))
    cure = units[4999]
    template = tables.template(cure, tables.Literals('both/consts.py'), tables.Literals('both/consts3.py'))
    save(ROOT / 'server/combat_gateway/lifecycle_data.json', dict(buildings=rows,
        cure=dict(unit_id=4999, unit_type=cure['unit_type'], sub_type=cure['sub_type'],
                  radius=cure['radius'], model_radius=cure['model_radius'], sight=cure['sight']),
        unit_templates={'4999': template}))
    inventory = [dict(guid=b['mapper']['id'], map_id=p['id'], unit_id=b['unit_id'],
                      sub_type=b['sub_type'], faction=b['mapper']['faction'],
                      delay_ms=p['delay_show_time'] * 1000,
                      trigger_distance=p.get('delay_show_distance', 800) * .1)
                 for b, p in match_placements(catalog, placements) if p.get('delay_show_time')]
    assert len(inventory) == 36
    assert sum(r['sub_type'] in (631, 632, 633) for r in inventory) == 18
    save(OUT / 'delay_show_inventory.json', inventory)
    save(OUT / 'cure_tower_mapping.json', tower_cure_positions(catalog, placements))
    data_paths = ('server/combat_gateway/startup_data.json', 'server/combat_gateway/lifecycle_data.json',
        'analysis/phase7c9-collision-replication/mapper_buildings.json',
        'analysis/phase7d2-removal-lifecycle/lifecycle_probe_inputs.json',
        'analysis/phase7d2-removal-lifecycle/native_lifecycle_validation.json',
        'analysis/phase7c6-startup-map-init/extract_startup_data.py',
        'analysis/phase7c7-pre228-startup/extract_pregame_data.py')
    save(OUT / 'data_hashes.json', {name: digest(ROOT / name) for name in data_paths})
    pinned = subprocess.run(['git', 'ls-files', 'server/*/tests/*'], cwd=ROOT,
                            capture_output=True, check=True, text=True).stdout.splitlines()
    save(OUT / 'closure7d2_test_hashes.json', {name: digest(ROOT / name) for name in pinned})
    (OUT / 'private').mkdir(exist_ok=True)
    (OUT / 'checkpoints').mkdir(exist_ok=True)
    print('Pinned', len(sources), 'recovered sources and', len(pinned), 'accepted test files; 36 delays, 6 cures')
