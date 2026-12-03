"""Preserve the failed frozen forecast as well as successful measured projections."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import verify_captures_v4 as prior
from force_model_v5 import predict, RootTerrain
from reference_models_v1 import expression
from server.combat_gateway.collision import f32


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return json.dumps(value, indent=2, sort_keys=True) + '\n'


def compare(data):
    expected = json.loads((HERE / 'force_predictions_v5.json').read_text())['cases']
    assert len(expected) == 14 and len(data['cases']) == 28 and not data['errors']
    assert data['native_sha256'] == prior.radius.prior.NATIVE
    assert data['run_env'] == 0 and data['fps'] == 30 and data['repetitions'] == 2
    rows = data['cases'][:14]
    strip = lambda r: {k:v for k,v in r.items() if k != 'repetition'}
    assert all(strip(a) == strip(b) for a,b in zip(rows, data['cases'][14:]))
    model = RootTerrain()
    out = []
    for row, frozen in zip(rows, expected):
        assert row['input'] == frozen['input']
        assert frozen == predict(row['input'], model)
        assert not row['start_obstacle'] and row['returns'] == dict(add_source=True, translate=True)
        assert len(row['frames']) == 18
        conditional = expression(row)
        xz, y, terrain, event_error = 0., 0., 0., []
        for frame, calc in zip(row['frames'], conditional):
            pos = frame['position']
            xz = max(xz, abs(pos['x']-calc['x']), abs(pos['z']-calc['z']))
            t = min(((frame['frame']+1)*1000//30)//33*33/1000., row['expression']['duration'])
            e = row['expression']
            relative = e['height_speed']*t + (e['height_acc']*.5-1./10000.)*t*t
            ground = model.sample(pos['x'], pos['z'])
            absolute = row['initial_position']['y'] + relative
            candidate_y = ground if frame['frame'] >= 12 else max(ground, f32(absolute))
            y = max(y, abs(pos['y']-candidate_y))
            terrain = max(terrain, abs(frame['terrain_height']-ground))
            observed = [(r['type'],r['speed']) for r in frame['records']['1']]
            want = [(r[0],r[1]) for r in calc['events']]
            if observed != want:
                event_error.append(dict(frame=frame['frame'], expected=want, observed=observed))
        out.append(dict(id=row['input']['id'], branch_exact=row['branch']==frozen['branch'],
                        landing_exact=row['resolved_destination']==frozen['resolved'],
                        native_landing=row['resolved_destination'], frozen_landing=frozen['resolved'],
                        conditional_xz_residual=xz, conditional_y_residual=y,
                        terrain_at_native_position_residual=terrain, own_faction_event_errors=event_error))
    return dict(cases=out, unique_cases=14, fresh_mappers=28, identical_repetitions=True,
                valid_clear_starts=14, exceptions=0,
                exact_frozen_landings=sum(r['landing_exact'] for r in out),
                exact_frozen_branches=sum(r['branch_exact'] for r in out),
                vertical_model='max(terrain, start_y + source_expression); reset at frame 12',
                vertical_scope='conditioned on actual native expression and xz, not independent full forecast',
                unexplained_frozen_failures=['height-force-02 diagonal ray: building raster omitted by v5 root grid'],
                failure_cause='INFERRED from ARM64 building constructor raster calls; runtime isolation pending',
                owner_approved=False, full_force_move_contract_complete=False)


def verify():
    prior.verify()
    pins = json.loads((HERE / 'force_provenance_v5.json').read_text())
    for name,digest in pins['files'].items():
        path = (ROOT / name).resolve()
        assert path.is_relative_to(ROOT) and sha(path)==digest, name
    preflight = json.loads((HERE / 'force_preflight_v5.json').read_text())
    assert preflight['cases']==14 and preflight['native_sha256']==prior.radius.prior.NATIVE
    for name,digest in preflight['hashes'].items():
        assert sha(ROOT/name)==digest, name
    for name in pins['exports']:
        record = json.loads((ROOT/name).read_text())
        assert record['native_sha256']==prior.radius.prior.NATIVE
        assert record['mapped_sha256']==prior.radius.prior.MAPPED
        assert record['readonly'] and record['noanalysis'] and not record['armv7_used']
        assert record['program']=='arm64-final:/arm64-mapped.bin'
        for filename,digest in record['files'].items():
            path = (ROOT/filename).resolve()
            assert path.is_relative_to(ROOT) and sha(path)==digest, filename
            if filename.endswith('-ghidra.log'):
                assert 'Discarding changes to the following read-only file: /arm64-mapped.bin' in path.read_text()
            elif filename.endswith('.txt') and not filename.endswith('-console.txt'):
                assert path.read_text().startswith(prior.radius.prior.MAPPED)
    public = json.loads((HERE/'native_force_v5.json').read_text())
    raw = (HERE/public['raw_path']).resolve()
    assert raw.is_relative_to(HERE/'private') and sha(raw)==public['raw_sha256']
    data = json.loads(raw.read_text())
    assert data==public['observation']
    private = HERE/'private/session6'
    build = json.loads((HERE/'build-force_probe_v5-session6.json').read_text())
    assert build['native_sha256']==prior.radius.prior.NATIVE
    assert build['probe_sha256']==sha(HERE/'force_probe_v5.py')
    assert build['overlay_sha256']==sha(private/'observer.nxs')
    assert build['buildings_sha256']==sha(ROOT/'analysis/phase7c9-collision-replication/mapper_buildings.json')
    assert json.loads((private/'package-hashes-before.json').read_text())[1]==prior.radius.prior.NATIVE
    assert (private/'neox.xml').read_bytes()==(private/'neox-restored.xml').read_bytes()
    documents = json.loads((private/'documents-before.json').read_text())
    for name,digest in documents.items():
        if not name.endswith('.npk'):
            path = (private/'Documents'/name).resolve()
            assert path.is_relative_to(private/'Documents') and sha(path)==digest
    restored = json.loads((HERE/'live/device_integrity-force-v5.json').read_text())
    assert restored['native_sha256']==prior.radius.prior.NATIVE and restored['document_count']==len(documents)==113
    for key in ['document_hashes_identical','neox_identical','apk_obb_native_identical',
                'npks_identical','guest_unchanged','client_stopped','generated_overlay_removed']:
        assert restored[key]
    result = compare(data)
    assert (HERE/'force_comparison_v5.json').read_text()==encoded(result)
    return dict(evidence_verified=True, exact_frozen_landings=result['exact_frozen_landings'],
                total=14, frozen_forecast_passed=False, restorations_verified=7, owner_approved=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seal',action='store_true')
    args = parser.parse_args()
    if args.seal:
        raw = HERE/'private/session6/phase7k0-b-force-v5.json'
        data = json.loads(raw.read_text())
        outputs = {'native_force_v5.json':dict(raw_path=str(raw.relative_to(HERE)).replace('\\','/'),
                    raw_sha256=sha(raw),observation=data), 'force_comparison_v5.json':compare(data)}
        for name,value in outputs.items():
            with (HERE/name).open('x',encoding='utf8') as stream:
                stream.write(encoded(value))
        names = ['evaluate_force_v5.py','force_preflight_v5.json','native_force_v5.json',
                 'force_comparison_v5.json','build-force_probe_v5-session6.json',
                 'live/device_integrity-force-v5.json']
        names += [p.name for p in HERE.glob('sight-export-*-v5.json')]
        with (HERE/'force_provenance_v5.json').open('x',encoding='utf8') as stream:
            stream.write(encoded(dict(files={str((HERE/n).relative_to(ROOT)).replace('\\','/'):sha(HERE/n) for n in names},
                         exports=[str((HERE/n).relative_to(ROOT)).replace('\\','/') for n in names if n.startswith('sight-export-') ])))
    print(json.dumps(verify(),indent=2))
