"""Validate isolated native masks against the accepted complete startup masks."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server.combat_gateway.mapper import DATA


if __name__ == '__main__':
    directory = OUT / 'private/maps'
    raw = json.loads((OUT / 'private/dynamic.json').read_text())
    footprints = {}
    bases = []
    summaries = []
    for native in raw['buildings']:
        row = native['building']
        assert native['added'] and native['removal_restores_base']
        assert not any(record['removed_terrain'] for record in native['footprints'])
        guid = row['mapper']['id']
        footprints[str(guid)] = dict(building=row,
            cells={'%d:%d' % (record['faction'], record['layer']): record['cells']
                   for record in native['footprints']})
    for faction in (1, 2):
        for layer in (0, 3):
            filename = 'base-%d-%d.bin' % (faction, layer)
            base = (directory / filename).read_bytes()
            all_native = (directory / ('all-%d-%d.bin' % (faction, layer))).read_bytes()
            baked = (directory / ('mask-%d-%d.bin' % (faction, layer))).read_bytes()
            counts = [0] * len(base)
            combined = bytearray(base)
            for record in footprints.values():
                for index in record['cells']['%d:%d' % (faction, layer)]:
                    counts[index] += 1
                    combined[index] = 128
            assert bytes(combined) == all_native == baked, 'native footprint union mismatch'
            bases.append(dict(faction=faction, layer=layer, file=filename,
                              sha256=hashlib.sha256(base).hexdigest(), size=len(base)))
            summaries.append(dict(faction=faction, layer=layer, cells=len(base),
                union_matches_accepted_mask_exactly=True,
                attributable_building_cells=sum(a != b for a, b in zip(base, baked)),
                overlapping_cells=sum(count > 1 for count in counts),
                maximum_overlap=max(counts)))
    catalog = dict(native_sha256=DATA['native_sha256'], radius=2, buildings=footprints)
    path = directory / 'dynamic-footprints.json'
    path.write_text(json.dumps(catalog, separators=(',', ':')) + '\n')
    manifest = dict(native_sha256=DATA['native_sha256'], radius=2,
        catalog=dict(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest()), bases=bases)
    (ROOT / 'server/combat_gateway/dynamic_mapper_data.json').write_text(json.dumps(manifest, indent=2) + '\n')
    result = dict(native_sha256=DATA['native_sha256'], isolated_buildings=len(footprints),
        faction_layer_combinations=4, isolated_sampled_cells=42 * sum(row['size'] for row in bases),
        all_removals_restore_base=True, terrain_preserved=True, grids=summaries,
        direct_mutation_checks=raw['checks'],
        source_deviation='Dev-controlled RemoveBuilding/add restore; normal tower SetDisableQuery is not obstacle removal')
    (OUT / 'native_dynamic_validation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
