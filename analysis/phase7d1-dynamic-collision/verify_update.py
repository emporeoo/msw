"""Reproduce replacement/overlap comparisons from retained native cell queries."""
import hashlib
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1]))
from server.combat_gateway.dynamic_obstacles import DynamicMapperAssets


if __name__ == '__main__':
    assets = DynamicMapperAssets(OUT / 'private/maps')
    world = assets.world
    results = []
    for state in ('baseline', 'replace', 'overlap', 'door-replace', 'door-overlap', 'restored'):
        if state == 'replace':
            world.update(21, 22)
        elif state == 'overlap':
            world.remove(22)
        elif state == 'door-replace':
            world.add(22)
            world.update(21, 43)
        elif state == 'door-overlap':
            world.remove(43)
        elif state == 'restored':
            world.add(43)
            world.update(21, 21)
        for faction in (1, 2):
            for layer in (0, 3):
                path = OUT / 'private/update-masks' / ('update-%s-%d-%d.bin' % (state, faction, layer))
                native = path.read_bytes()
                actual = bytes(128 if cell & 0xf0 else 0 for cell in assets.grid(faction, layer).cells)
                assert len(native) == len(actual)
                results.append(dict(state=state, faction=faction, layer=layer, cells=len(native),
                    mismatches=sum(left != right for left, right in zip(native, actual)),
                    sha256=hashlib.sha256(native).hexdigest()))
    record = dict(states=6, faction_layer_combinations=4,
        sampled_cells=sum(row['cells'] for row in results),
        mismatches=sum(row['mismatches'] for row in results),
        native_boundary='RemoveBuilding(old identity) then AddBuilding(new verified placement with old identity)',
        results=results)
    (OUT / 'native_update_validation.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({key: value for key, value in record.items() if key != 'results'}))
    raise SystemExit(bool(record['mismatches']))
