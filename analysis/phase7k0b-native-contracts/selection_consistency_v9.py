"""REVIEW_v9 R9-6: script the v1 rotated fan/rectangle check against the v9 shape module."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
import domain_sweep_v9 as v9
import selection_model_v8 as model
import selection_shapes_v9 as shapes


def v1():
    data = json.loads((HERE / 'private/session0/phase7k0-b-shapes-v1.json').read_text())
    rows = v9.buildings()
    hostile_buildings = {b['mapper']['id'] for b in rows if b['mapper']['faction'] == 2}
    layouts = outputs = 0
    for row in data['cases']:
        if row['input']['kind'] not in ('fan', 'rectangle'):
            continue
        w = model.World()
        for b in rows:
            m = b['mapper']
            w.add_building(m['id'], m['x'], m['z'], m['model_radius'])
        w.add_unit(900001, -320., -350.)
        for point in row['points']:
            w.add_unit(point['id'], *point['requested'])
        predicted = shapes.aggregate(w, row['input']['kind'], *row['args'][:5],
                                     hostile_units={p['id'] for p in row['points']},
                                     hostile_buildings=hostile_buildings)
        for query in row['queries']:
            assert predicted == query['members'], row['input']['id']
            outputs += 1
        layouts += 1
    return layouts, outputs


if __name__ == '__main__':
    layouts, outputs = v1()
    print(json.dumps(dict(v1_rows=layouts, v1_ordered_outputs=outputs, passed=True)))
