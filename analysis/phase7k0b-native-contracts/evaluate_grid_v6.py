"""Verify frozen circle raster, ray and public region comparisons and preservation."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import verify_captures_v4 as prior
from terrain_model_v4 import RootTerrain
from circle_grid_v6 import with_circles, same_region
from reference_models_v1 import ray
import evaluate_force_v5 as previous
import bindings_v6
from reference_models_v1 import expression
from server.combat_gateway.collision import f32


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return json.dumps(value, indent=2, sort_keys=True) + '\n'


def compare(data):
    frozen = json.loads((HERE/'grid_predictions_v6.json').read_text())
    expected = frozen['cases']
    assert len(expected)==6 and len(data['cases'])==12 and not data['errors']
    assert len(frozen['points'])==484 and len(frozen['pairs'])==8 and len(frozen['angles'])==6
    assert data['native_sha256']==prior.radius.prior.NATIVE
    assert data['run_env']==0 and data['fps']==30 and data['repetitions']==2
    strip = lambda r: {k:v for k,v in r.items() if k!='repetition'}
    assert all(strip(a)==strip(b) for a,b in zip(data['cases'][:6],data['cases'][6:]))
    buildings = json.loads((ROOT/'analysis/phase7c9-collision-replication/mapper_buildings.json').read_text())
    out=[]
    for actual,expected in zip(data['cases'][:6],expected):
        spec = expected['input']
        assert actual['input']==spec and actual['add_source'] is True
        if spec['mode']=='none': selected=[]
        elif spec['mode']=='all': selected=buildings
        else:
            item=json.loads(json.dumps(next(b for b in buildings if b['mapper']['id']==27)))
            item['mapper'].update(radius=spec['radius'],obstacle_class=spec['obstacle_class'])
            selected=[item]
        assert len(actual['building_returns'])==len(selected)
        assert all(value is True for value in actual['building_returns'])
        model=RootTerrain()
        model.grid=with_circles(model.grid,selected)
        derived=dict(input=spec,obstacle=[not model.grid.clear(*a) for a in frozen['points']],
                     regions=[same_region(model,*pair) for pair in frozen['pairs']],
                     rays=[ray(model.grid,[-450.,-450.],angle) for angle in frozen['angles']])
        assert derived==expected
        for name in ['obstacle','regions','rays']:
            assert len(actual[name])==len(expected[name])
        out.append(dict(id=spec['id'],obstacle_mismatches=sum(a!=b for a,b in zip(actual['obstacle'],expected['obstacle'])),
                        region_mismatches=sum(a!=b for a,b in zip(actual['regions'],expected['regions'])),
                        ray_mismatches=sum(a!=b for a,b in zip(actual['rays'],expected['rays']))))
    assert all(r[k]==0 for r in out for k in ['obstacle_mismatches','region_mismatches','ray_mismatches'])
    return dict(cases=out,unique_cases=6,fresh_mappers=12,identical_repetitions=True,exceptions=0,
                obstacle_queries=2904,region_pairs=48,ray_queries=36,all_frozen_predictions_exact=True,
                scope='root map, map_class 0, isolated circle at fixed center and local full-scene grid; OBBs open',
                region_scope='eight pairs repeated under six building setups, not direct region-plane introspection',
                owner_approved=False,full_force_move_contract_complete=False)


def verify():
    previous.verify()
    assert bindings_v6.derive()==json.loads((HERE/'bindings_v6.json').read_text())
    pins = json.loads((HERE / 'grid_provenance_v6.json').read_text())
    for name,digest in pins['files'].items():
        path = (ROOT / name).resolve()
        assert path.is_relative_to(ROOT) and sha(path)==digest, name
    preflight = json.loads((HERE / 'grid_preflight_v6.json').read_text())
    assert preflight['native_sha256']==prior.radius.prior.NATIVE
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
    public = json.loads((HERE/'native_grid_v6.json').read_text())
    raw = (HERE/public['raw_path']).resolve()
    assert raw.is_relative_to(HERE/'private') and sha(raw)==public['raw_sha256']
    data = json.loads(raw.read_text())
    assert data==public['observation']
    private = HERE/'private/session7'
    build = json.loads((HERE/'build-grid_probe_v6-session7.json').read_text())
    assert build['native_sha256']==prior.radius.prior.NATIVE
    assert build['probe_sha256']==sha(HERE/'grid_probe_v6.py')
    assert build['overlay_sha256']==sha(private/'observer.nxs')
    assert build['buildings_sha256']==sha(ROOT/'analysis/phase7c9-collision-replication/mapper_buildings.json')
    assert json.loads((private/'package-hashes-before.json').read_text())[1]==prior.radius.prior.NATIVE
    assert (private/'neox.xml').read_bytes()==(private/'neox-restored.xml').read_bytes()
    documents = json.loads((private/'documents-before.json').read_text())
    for name,digest in documents.items():
        if not name.endswith('.npk'):
            path = (private/'Documents'/name).resolve()
            assert path.is_relative_to(private/'Documents') and sha(path)==digest
    restored = json.loads((HERE/'live/device_integrity-grid-v6.json').read_text())
    assert restored['native_sha256']==prior.radius.prior.NATIVE and restored['document_count']==len(documents)==113
    for key in ['document_hashes_identical','neox_identical','apk_obb_native_identical',
                'npks_identical','guest_unchanged','client_stopped','generated_overlay_removed']:
        assert restored[key]
    result = compare(data)
    assert (HERE/'grid_comparison_v6.json').read_text()==encoded(result)
    return dict(evidence_verified=True,all_frozen_predictions_exact=True,unique_cases=6,
                obstacle_queries=2904,region_pairs=48,ray_queries=36,
                restorations_verified=8,owner_approved=False)



if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seal',action='store_true')
    args = parser.parse_args()
    if args.seal:
        raw = HERE/'private/session7/phase7k0-b-grid-v6.json'
        data = json.loads(raw.read_text())
        outputs = {'native_grid_v6.json':dict(raw_path=str(raw.relative_to(HERE)).replace('\\','/'),
                    raw_sha256=sha(raw),observation=data), 'grid_comparison_v6.json':compare(data)}
        for name,value in outputs.items():
            with (HERE/name).open('x',encoding='utf8') as stream:
                stream.write(encoded(value))
        names = ['evaluate_grid_v6.py','bindings_v6.py','bindings_v6.json','grid_preflight_v6.json','native_grid_v6.json',
                 'grid_comparison_v6.json','build-grid_probe_v6-session7.json',
                 'live/device_integrity-grid-v6.json']
        # Earlier export records are checked by the nested v5 verifier.
        with (HERE/'grid_provenance_v6.json').open('x',encoding='utf8') as stream:
            stream.write(encoded(dict(files={str((HERE/n).relative_to(ROOT)).replace('\\','/'):sha(HERE/n) for n in names},
                         exports=[str((HERE/n).relative_to(ROOT)).replace('\\','/') for n in names if n.startswith('sight-export-') ])))
    print(json.dumps(verify(),indent=2))
