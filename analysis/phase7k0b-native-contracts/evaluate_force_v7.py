"""Verify independent full force forecasts and the complete preservation graph."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import verify_captures_v4 as prior
import force_forecast_v7 as forecast_model
import evaluate_grid_v6 as previous
import bindings_v6
from reference_models_v1 import expression
from server.combat_gateway.collision import f32


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return json.dumps(value, indent=2, sort_keys=True) + '\n'


def compare(data):
    expected=json.loads((HERE/'force_predictions_v7.json').read_text())['cases']
    assert len(expected)==16 and len(data['cases'])==32 and not data['errors']
    assert data['native_sha256']==prior.radius.prior.NATIVE
    assert data['run_env']==0 and data['fps']==30 and data['repetitions']==2
    strip=lambda r:{k:v for k,v in r.items() if k!='repetition'}
    assert all(strip(a)==strip(b) for a,b in zip(data['cases'][:16],data['cases'][16:]))
    buildings=json.loads((ROOT/'analysis/phase7c9-collision-replication/mapper_buildings.json').read_text())
    model=forecast_model.terrain(buildings)
    out=[]
    for row,frozen in zip(data['cases'][:16],expected):
        assert row['input']==frozen['input']
        assert frozen==forecast_model.forecast(row['input'],model)
        assert not row['start_obstacle'] and row['returns']==dict(add_source=True,translate=True)
        assert len(row['frames'])==len(frozen['frames'])==18
        expression_fields={key:row['expression'][key]==value for key,value in frozen['expression'].items()}
        frame_errors=[];xz=0.;y=0.;ground=0.;record_residual=0.
        for actual,predicted in zip(row['frames'],frozen['frames']):
            assert actual['frame']==predicted['frame']
            pos=actual['position']
            xz=max(xz,abs(pos['x']-predicted['x']),abs(pos['z']-predicted['z']))
            y=max(y,abs(pos['y']-predicted['y']))
            ground=max(ground,abs(actual['terrain_height']-predicted['terrain']))
            records=actual['records']['1'];want=predicted['records']
            if len(records)!=len(want):
                frame_errors.append(dict(frame=actual['frame'],reason='record-count'))
                continue
            for observed,expected_record in zip(records,want):
                if set(observed)!=set(expected_record):
                    frame_errors.append(dict(frame=actual['frame'],reason='record-fields'))
                    continue
                for key,value in expected_record.items():
                    if key in ['x1','z1']:
                        record_residual=max(record_residual,abs(observed[key]-value))
                    elif observed[key]!=value:
                        frame_errors.append(dict(frame=actual['frame'],field=key,expected=value,actual=observed[key]))
        out.append(dict(id=row['input']['id'],branch_exact=row['branch']==frozen['branch'],
                        requested_exact=row['requested_destination']==frozen['requested'],
                        landing_exact=row['resolved_destination']==frozen['resolved'],
                        expression_field_exact=expression_fields,
                        xz_residual=xz,y_residual=y,terrain_residual=ground,
                        movement_position_residual=record_residual,trans_errors=frame_errors))
    return dict(cases=out,unique_cases=16,fresh_mappers=32,identical_repetitions=True,
                exceptions=0,exact_requested=sum(r['requested_exact'] for r in out),
                exact_landings=sum(r['landing_exact'] for r in out),
                exact_branches=sum(r['branch_exact'] for r in out),
                exact_expression_cases=sum(all(r['expression_field_exact'].values()) for r in out),
                max_xz_residual=max(r['xz_residual'] for r in out),max_y_residual=max(r['y_residual'] for r in out),
                max_terrain_residual=max(r['terrain_residual'] for r in out),
                trans_error_count=sum(len(r['trans_errors']) for r in out),
                scope='independent forecast from frozen inputs; root map class0 circle grid, 400ms rate .5',
                owner_approved=False,full_force_move_contract_complete=False)


def verify():
    previous.verify()
    assert bindings_v6.derive()['native_sha256']==prior.radius.prior.NATIVE
    pins = json.loads((HERE / 'force_provenance_v7.json').read_text())
    for name,digest in pins['files'].items():
        path = (ROOT / name).resolve()
        assert path.is_relative_to(ROOT) and sha(path)==digest, name
    preflight = json.loads((HERE / 'force_preflight_v7.json').read_text())
    assert preflight['cases']==16 and preflight['native_sha256']==prior.radius.prior.NATIVE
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
    public = json.loads((HERE/'native_force_v7.json').read_text())
    raw = (HERE/public['raw_path']).resolve()
    assert raw.is_relative_to(HERE/'private') and sha(raw)==public['raw_sha256']
    data = json.loads(raw.read_text())
    assert data==public['observation']
    private = HERE/'private/session8'
    build = json.loads((HERE/'build-force_probe_v7-session8.json').read_text())
    assert build['native_sha256']==prior.radius.prior.NATIVE
    assert build['probe_sha256']==sha(HERE/'force_probe_v7.py')
    assert build['overlay_sha256']==sha(private/'observer.nxs')
    assert build['buildings_sha256']==sha(ROOT/'analysis/phase7c9-collision-replication/mapper_buildings.json')
    assert json.loads((private/'package-hashes-before.json').read_text())[1]==prior.radius.prior.NATIVE
    assert (private/'neox.xml').read_bytes()==(private/'neox-restored.xml').read_bytes()
    documents = json.loads((private/'documents-before.json').read_text())
    for name,digest in documents.items():
        if not name.endswith('.npk'):
            path = (private/'Documents'/name).resolve()
            assert path.is_relative_to(private/'Documents') and sha(path)==digest
    restored = json.loads((HERE/'live/device_integrity-force-v7.json').read_text())
    assert restored['native_sha256']==prior.radius.prior.NATIVE and restored['document_count']==len(documents)==113
    for key in ['document_hashes_identical','neox_identical','apk_obb_native_identical',
                'npks_identical','guest_unchanged','client_stopped','generated_overlay_removed']:
        assert restored[key]
    result = compare(data)
    assert (HERE/'force_comparison_v7.json').read_text()==encoded(result)
    return dict(evidence_verified=True,exact_landings=result['exact_landings'],
                exact_branches=result['exact_branches'],exact_expression_cases=result['exact_expression_cases'],
                max_xz_residual=result['max_xz_residual'],max_y_residual=result['max_y_residual'],
                trans_errors=result['trans_error_count'],total=16,restorations_verified=9,owner_approved=False)



if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seal',action='store_true')
    args = parser.parse_args()
    if args.seal:
        raw = HERE/'private/session8/phase7k0-b-force-v7.json'
        data = json.loads(raw.read_text())
        outputs = {'native_force_v7.json':dict(raw_path=str(raw.relative_to(HERE)).replace('\\','/'),
                    raw_sha256=sha(raw),observation=data), 'force_comparison_v7.json':compare(data)}
        for name,value in outputs.items():
            with (HERE/name).open('x',encoding='utf8') as stream:
                stream.write(encoded(value))
        names = ['evaluate_force_v7.py','force_preflight_v7.json','native_force_v7.json',
                 'force_comparison_v7.json','build-force_probe_v7-session8.json',
                 'live/device_integrity-force-v7.json']
        # Prior exports are checked by the nested v6 verifier.
        with (HERE/'force_provenance_v7.json').open('x',encoding='utf8') as stream:
            stream.write(encoded(dict(files={str((HERE/n).relative_to(ROOT)).replace('\\','/'):sha(HERE/n) for n in names},
                         exports=[str((HERE/n).relative_to(ROOT)).replace('\\','/') for n in names if n.startswith('sight-export-') ])))
    print(json.dumps(verify(),indent=2))
