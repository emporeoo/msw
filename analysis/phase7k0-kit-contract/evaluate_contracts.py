"""Seal repeated native measurements; never hide a reference-model mismatch."""
import json
import math
import sys
from phase import PHASE,ROOT,NATIVE,sha
from extract import encoded
import reference_models as m


def residual(a,b):return max(abs(a[k]-b[k]) for k in ['x','y','z'])


def propose(out,position=0.,speed=0.,direction=0.):
    up=lambda v:math.ceil(v*1000000)/1000000
    out.update(proposed_class='GX' if position==speed==direction==0 else 'GB',
               proposed_bound=up(position),proposed_speed_bound=up(speed),
               proposed_direction_bound=up(direction),proposed_frame_bound=0)


def compare(row,grid):
    spec=row['input'];kind=spec['kind'];frames=row['frames'];count=len(frames)
    out=dict(id=row['id'],kind=kind,model_available=False,proposed_class=None,owner_approved=False)
    if kind=='bullet':
        predicted=m.bullet(row['registration'],spec['mode'],count,spec)
        if predicted:
            pe=max(residual(a['position'],b['position']) for a,b in zip(predicted,frames))
            se=max(abs(a['speed']-b['speed']) for a,b in zip(predicted,frames))
            de=max(max(abs(a['direction'][k]-b['direction'][k]) for k in ['x','y']) for a,b in zip(predicted,frames))
            mismatch=[i for i,(a,b) in enumerate(zip(predicted,frames)) if a['events']!=b['events'] or a['status']!=b['status']]
            out.update(model_available=True,max_coordinate_error=pe,event_mismatch_frames=mismatch,max_speed_error=se,max_direction_error=de)
            if not mismatch:propose(out,pe,se,de)
        out['scope']=('Registered single bullet and original flags in the fixed fixture. Source missile type and native bullet type are separate enums. '
                      'Headings are +x/-x only (guided-moving excepted) and speed is 100: rotated headings, oriented collision footprints '
                      'and other speeds are unmeasured. Review: type 7 first-frame term is a single-speed fit.')
    elif kind=='expression':
        destination,predicted=m.expression_case(spec,count,grid)
        pe=max(residual(a['position'],b['position']) for a,b in zip(predicted,frames))
        actual=[[{k:v[k] for k in ['type','speed','x1','z1']} for v in f['records']['1'] if v['id']==900001 and v['type']==5] for f in frames]
        mismatch=[i for i,(a,b) in enumerate(zip(predicted,actual)) if [(v['type'],v['speed']) for v in a['events']]!=[(v['type'],v['speed']) for v in b]]
        er=max([abs(a[k]-b[k]) for p,events in zip(predicted,actual) for a,b in zip(p['events'],events) for k in ['x1','z1']] or [0])
        out.update(model_available=True,predicted_destination=destination,max_coordinate_error=pe,
                   max_event_coordinate_error=er,event_mismatch_frames=mismatch,full_source_expression=False)
        if 'resolved_destination' in row:out['destination_exact']=destination==row['resolved_destination']
        if not mismatch:propose(out,max(pe,er))
        out['scope']=('One-second authored expression and source-defined penetrate landing branch. Full source speed/height/animation/control-reduction '
                      'behavior remains GM candidate. Review: the non-penetrate _CalcNoPenetrateFMPos path (150 force rows, including 1001 spl2) is unmeasured.')
    elif kind=='teleport':
        predictions=[dict(nearest=m.nearest(grid,*f['query'],20.),obstacle=not grid.clear(*f['query']),obstacle2=not grid.clear(*f['query'])) for f in frames]
        mismatches=[i for i,(a,b) in enumerate(zip(predictions,frames)) if any(a[k]!=b[k] for k in a)]
        out.update(model_available=True,query_mismatches=mismatches,query_count=count)
        if not mismatches:propose(out)
        out['scope']='Layer-0 nearest-point API, radius 20, static terrain. No teleport notification claim.'
    elif kind in ['trigger','sight']:
        predicted=(m.trigger if kind=='trigger' else m.visibility)(spec['mode'],count)
        mismatches=[i for i,(a,b) in enumerate(zip(predicted,frames)) if any(a[k]!=b[k] for k in a)]
        out.update(model_available=True,event_mismatch_frames=mismatches)
        if not mismatches:propose(out)
        out['scope']='Circle/polygon point and unit trigger membership/events.' if kind=='trigger' else 'Two units, factions 0/1/2, 100ms refresh, explicit invisibility toggles. No grass/terrain-occlusion generalization.'
    elif kind=='path':
        predicted=m.clear_path(spec['mode'],count) if not spec.get('terrain') else m.grid_path(grid,spec['start'],[spec['start'][0]+80,spec['start'][1]],count)
        if predicted:out.update(model_available=True,max_coordinate_error=max(residual(a,b['position']) for a,b in zip(predicted,frames)))
        if not spec.get('terrain') and spec['mode'] in ['position','unit','crowding']:
            target=-260. if spec['mode']=='unit' else -240.
            stop=next(i for i in range(1,count) if predicted[i]==predicted[i-1])
            expected=[(0,1,3600,-320.,-350.,target,-350.,target,-350.,0),(stop,2,0,predicted[stop]['x'],-350.,0.,0.,0.,0.,0)]
            actual=[(f['frame'],v['type'],v['speed'],v['x1'],v['z1'],v['x2'],v['z2'],v['x3'],v['z3'],v['guid']) for f in frames for v in f['records']['1'] if v['id']==900001 and v['type'] in [1,2]]
            out['own_WALK_STOP_exact']=expected==actual
            if spec['mode']=='crowding':
                # Review correction: crowd units were registered with SetNoObstacle(True), so this repeats path-position.
                out['fixture_defect']='Crowd units have SetNoObstacle(True); positions and own WALK/STOP equal path-position. Not crowding evidence.'
            elif expected==actual:propose(out,out['max_coordinate_error'])
        out['scope']='Own-unit own-faction WALK/STOP and position. General routes, moving-target repaths and observer AOI remain GM candidates.'
    elif kind=='fly':
        if spec.get('terrain') and spec['mode']=='flying':
            x,z=spec['start'];target=x+spec['distance'];predicted=[]
            for _ in frames:
                if target-x>=1.:x=m.f32(x+m.f32(36/30))
                predicted.append(dict(x=x,y=1.,z=z))
        elif spec.get('terrain'):
            start=spec['start'];predicted=m.grid_path(grid,start,[start[0]+spec['distance'],start[1]],count)
        else:predicted=None
        if predicted:out.update(model_available=True,max_coordinate_error=max(residual(a,b['position']) for a,b in zip(predicted,frames)))
        out['scope']='Layer-2 switch and passability measured. Ground model is ordinary A*, not native hierarchy/tie order. No full proposal from positions alone.'
    elif kind=='shape':
        predicted=m.shape_members(row,grid)
        mismatch=[i for i,f in enumerate(frames) if sorted(f['members'])!=predicted]
        out.update(model_available=True,predicted_members=predicted,membership_mismatch=mismatch,
                   unordered_membership_class='GX' if not mismatch else None)
        out['scope']=('Membership sets only. Ordered ties unmodeled. Source-guarded negative rectangle is not a native query. '
                      'Orientation 0 only; AGGREGATE_MODEL_RADIUS had no observable effect; this model omits static buildings '
                      '(review_checks.json adds them).')
    if out['proposed_class'] is None:out.update(proposed_class='GM',requires_owner_exception=True,status='OPEN: full native reproduction not established')
    return out


def derive():
    sys.path.insert(0,str(ROOT))
    from server.combat_gateway.mapper import MapperAssets
    grid=MapperAssets(ROOT/'analysis/phase7c9-collision-replication/private/maps').grid(1,0)
    captures=[];results=[]
    files=[('session0/native-4.json','probe-build-native-4.json'),('session5/geometry-1.json','probe-build-geometry_probe.json'),('session7/extremes-1.json','probe-build-extreme_probe.json')]
    files.append(('session8/grazing-1.json','probe-build-grazing_probe.json'))
    for file,build in files:
        path=PHASE/'private'/file;raw=json.loads(path.read_text());rows=raw['cases'];n=len(rows)//2
        assert raw['run_env']==0 and raw['fps']==30 and not raw['errors'] and len(rows)==2*n
        for a,b in zip(rows[:n],rows[n:]):assert {k:v for k,v in a.items() if k!='repetition'}=={k:v for k,v in b.items() if k!='repetition'}
        json.dumps(raw,allow_nan=False)
        captures.append(dict(raw_sha256=sha(path),raw_path='private/'+file,unique_cases=n,probe_build=json.loads((PHASE/build).read_text()),oracle=raw))
        for row in rows[:n]:
            out=compare(row,grid);out.update(capture=file,measured=True,repeated_exact=True);results.append(out)
    return (dict(native_sha256=NATIVE,evidence_tier='ARM64 client RUN_ENV_SERVER stand-in, never original dedicated-server parity',
                 fresh_mapper_per_case=True,repetitions=2,repeat_exact=True,case_count=len(results),captures=captures),
            dict(model_sha256=sha(PHASE/'reference_models.py'),methodology='Inputs, source formulas and independent grid arithmetic only. No recorded-output lookup.',
                 event_bounds_policy='No timing tolerance. GX/GB require exact event identity/frame in the stated projection. GM remains open work.',cases=results))


if __name__=='__main__':
    oracle,comparison=derive()
    for name,out in [('native_kit_oracle.json',oracle),('native_model_comparison.json',comparison)]:
        if '--check' in sys.argv:assert (PHASE/name).read_bytes()==encoded(out),name
        else:(PHASE/name).write_bytes(encoded(out))
    print(oracle['case_count'],'unique native cases, two exact repetitions;', {c:sum(r['proposed_class']==c for r in comparison['cases']) for c in ['GX','GB','GM']})
