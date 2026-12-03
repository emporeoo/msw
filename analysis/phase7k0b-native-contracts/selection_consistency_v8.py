"""Check the v8 lifecycle model against preserved v2 tie and v3 circle captures."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
import selection_model_v8 as model
import selection_predictions_v8 as frozen

POINTS = [(20., 0.), (0., 20.), (-20., 0.), (0., -20.)]
CENTER = (-320., -350.)


def v3():
    public = json.loads((HERE / 'native_ties_v3.json').read_text())
    raw = json.loads((HERE / public['raw_path']).read_text())
    checked = 0
    for row in raw['cases'][:6]:
        spec = dict(center=list(CENTER), radius=row['input']['radius'], units=[],
                    reverse=row['input']['reverse'], kind='static')
        _, query = frozen.world(spec, frozen.HYPOTHESES['primary'])
        assert query() == row['queries'][1]['members'], row['input']['id']
        checked += 1
    return checked


def v2():
    raw = json.loads((HERE / 'private/session3/phase7k0-b-ties-v2.json').read_text())
    checked = 0
    for row in raw['cases'][:8]:
        spec = row['input']
        if spec['kind'] != 'ties':
            continue
        world = model.World()
        world.add_unit(900001, *CENTER)
        for i in spec['order']:
            world.add_unit(spec['ids'][i], CENTER[0] + POINTS[i][0], CENTER[1] + POINTS[i][1])
        query = lambda: world.circle(CENTER, 30., set(spec['ids']), set())
        assert query() == row['queries'][1]['members'], spec['id']
        checked += 1
        if spec.get('reinsert'):
            guid = spec['ids'][spec['order'][0]]
            world.remove_unit(guid)
            assert query() == row['after_remove'], spec['id']
            point = POINTS[spec['order'][0]]
            world.add_unit(guid, CENTER[0] + point[0], CENTER[1] + point[1])
            assert query() == row['after_reinsert'], spec['id']
            checked += 2
    return checked


if __name__ == '__main__':
    print(json.dumps(dict(v3_sequences=v3(), v2_projections=v2(), passed=True)))
