"""Retrospective complete-field validation; v14 frozen predictions remain unchanged."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import force_rate_v14 as v14


def validate(data):
    frozen = json.loads((HERE / 'force_rate_frozen_v14.json').read_text())
    assert frozen == v14.forecast(), 'frozen model drift'
    assert data['native_sha256'] == v14.v9.NATIVE and data['run_env'] == 0 and data['fps'] == 30
    assert not data['errors'] and len(data['cases']) == 2 * v14.CASES
    terrain = v14.model.terrain(v14.v9.buildings())
    residual_xz = residual_y = residual_trans = 0.0
    records = frames = 0
    flat = True
    first, second = data['cases'][:v14.CASES], data['cases'][v14.CASES:]
    for actual, repeated, want in zip(first, second, frozen['cases']):
        strip = lambda row: {k: v for k, v in row.items() if k != 'repetition'}
        assert strip(actual) == strip(repeated), 'repetition mismatch'
        assert actual['input'] == want['input']
        assert actual['returns'] == {'add_source': True, 'translate': True}
        assert not actual['start_obstacle']
        assert actual['resolved_destination'] == want['resolved'] and actual['branch'] == want['branch']
        assert len(actual['frames']) == len(want['frames']) == v14.FRAMES, 'frame count'
        base = v14.model.forecast(want['input'], terrain)
        assert actual['initial_position']['y'] == base['start'][1]
        for observed, predicted in zip(actual['frames'], want['frames']):
            frame = predicted['frame']
            assert observed['frame'] == frame
            elapsed = (frame + 1) * 1000 // 15
            duration = base['expression']['duration']
            t = min(elapsed // 33 * 33 / 1000, duration)
            height = terrain.sample(predicted['x'], predicted['z'])
            expression = base['expression']
            vertical = expression['height_speed'] * t + (expression['height_acc'] * .5 - 1 / 10000) * t * t
            y = height if elapsed // 33 * 33 / 1000 >= duration else max(height, v14.f32(base['start'][1] + vertical))
            pos = observed['position']
            residual_xz = max(residual_xz, abs(pos['x'] - predicted['x']), abs(pos['z'] - predicted['z']))
            residual_y = max(residual_y, abs(pos['y'] - y))
            assert pos['r'] == 0 and pos['o'] == 0
            flat = flat and y == pos['y'] == height == observed['terrain_height'] == 0
            got = observed['records']['1']
            assert len(got) == len(predicted['records']), 'TRANS count'
            for record, forecast in zip(got, predicted['records']):
                expected = dict(type=5, speed=forecast['code'], id=900001, guid=0,
                                x1=forecast['x'], z1=forecast['z'], x2=0., z2=0., x3=0., z3=0.)
                assert set(record) == set(expected), 'TRANS fields'
                for key, value in expected.items():
                    if key in ('x1', 'z1'):
                        residual_trans = max(residual_trans, abs(record[key] - value))
                    else:
                        assert record[key] == value, ('TRANS field', frame, key)
                records += 1
            frames += 1
    assert residual_xz <= .000031 and residual_trans <= .000031 and residual_y <= .000002
    return dict(cases=v14.CASES, frames=frames, own_faction_trans_records=records,
                max_xz=residual_xz, max_y=residual_y, max_trans_position=residual_trans,
                other_trans_fields_exact=True, event_frames_exact=True,
                identical_repetitions=True, all_heights_zero=flat,
                scope='Retrospective v14 flat fixtures only; other-faction code-4 sight records are not TRANS',
                native_sha256=v14.v9.NATIVE, capture_sha256=v14.v9.sha(v14.CAPTURE),
                frozen_sha256=v14.v9.sha(HERE / 'force_rate_frozen_v14.json'),
                validator_sha256=v14.v9.sha(Path(__file__)), owner_approved=False)


if __name__ == '__main__':
    result = validate(json.loads(v14.CAPTURE.read_text()))
    target = HERE / 'force_rate_validation_v14_v2.json'
    text = json.dumps(result, indent=2) + '\n'
    if '--write' in sys.argv:
        with target.open('x', encoding='utf-8') as stream:
            stream.write(text)
    else:
        assert target.read_text() == text
    print(text)
