"""Compare natural cast channels without filtering away non-geometric differences."""
from collections import Counter
import json
import sys
from phase import PHASE,sha
from extract import encoded


def notify(row):
    if row['kind']!='notify':return None,[]
    args=row['args']
    for i,a in enumerate(args):
        if isinstance(a,str) and a.startswith('Notify'):return a,args[i+1:]
    return None,[]


def shape(v):
    if isinstance(v,dict):
        if 'guid' in v and 'type' in v:return 'unit-reference'
        if {'x','y','z'}<=v.keys():return 'vector'
        return {k:shape(x) for k,x in sorted(v.items())}
    if isinstance(v,list):return [shape(x) for x in v]
    return type(v).__name__


def derive():
    pilots=[];observations={}
    for hero,spell,file in [(1001,100121,'session3/training-final.jsonl'),(1014,101411,'session4/ranged-final.jsonl')]:
        path=PHASE/'private'/file
        rows=[json.loads(l) for l in path.read_text().splitlines()]
        starts=[];casts=[]
        for i,r in enumerate(rows):
            name,args=notify(r)
            if name:
                for j,arg in enumerate(args):
                    key=str(j);ob=observations.setdefault(name,{}).setdefault(key,[]);t=shape(arg)
                    if t not in ob:ob.append(t)
            state=r.get('state')
            if name=='NotifySpellStart' and isinstance(state,dict) and args[0].get('guid')==state.get('guid') and args[2]==spell:
                starts.append((i,r,args))
        for i,start,args in starts:
            tick=start['core_tick'];guid=start['state']['guid'];notifies=[];events=[];samples=[]
            for r in rows[i:]:
                if r['core_tick'] is None or r['core_tick']>tick+2000:break
                name,a=notify(r)
                if name and a and isinstance(a[0],dict) and a[0].get('guid')==guid:
                    notifies.append(name)
                    samples.append(dict(offset_ms=r['core_tick']-tick,name=name,argument_types=[shape(v) for v in a]))
                if r['kind']=='event' and r['unit']==guid:events.append(r['event'])
            casts.append(dict(tick=tick,level=start['state']['level'],hp=start['state']['hp'],shield=start['state']['shield'],
                buffs=start['state']['buffs'],cooldowns=start['state']['cooldowns'],
                spell_id=spell,cooldown=args[3],encoded_health=args[4],encoded_mana=args[5],resource=args[6],param=args[7],
                notify_sequence=notifies,event_sequence=events,notifications=samples))
        assert len(casts)==4
        pilots.append(dict(hero=hero,spell=spell,raw_path='private/'+file,raw_sha256=sha(path),
            records=len(rows),record_kinds=dict(Counter(r['kind'] for r in rows)),casts=casts,
            notification_names_stable=all(c['notify_sequence']==casts[0]['notify_sequence'] for c in casts),
            event_names_stable=all(c['event_sequence']==casts[0]['event_sequence'] for c in casts),
            encoded_non_geometry_state_stable=all((c['encoded_health'],c['encoded_mana'])==(casts[0]['encoded_health'],casts[0]['encoded_mana']) for c in casts)))
    return dict(pilots=pilots,notification_argument_observations=observations,
        window_ms=2000,filter='First-argument owner unit for notification channel; exact own eventPublish channel. No event IDs removed.',
        staged=False,rng_seeded=False,geometry_contract_evidence=False,
        verdict='NO-GO as an unconditional full non-geometric sequence oracle. GO for diagnostic notification order and schema samples only.',
        reasons=['Captain event sequence differs even at the same natural hero level.',
                 'HP/mana and level change naturally; exact non-geometric arguments are not stable.',
                 'Four low-interaction casts per hero do not establish hit, kill, all-slot or full-kit sequence coverage.'])


if __name__=='__main__':
    out=derive()
    if '--check' in sys.argv:assert (PHASE/'trace_pilot.json').read_bytes()==encoded(out)
    else:(PHASE/'trace_pilot.json').write_bytes(encoded(out))
    print('Trace pilot:',[(p['hero'],len(p['casts'])) for p in out['pilots']],out['verdict'])
