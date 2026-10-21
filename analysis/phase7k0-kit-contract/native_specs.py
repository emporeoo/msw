"""Generate isolated native research cases, independent of oracle output."""
import json
import math
from phase import PHASE
import source as s


def cases():
    matrix=json.loads((PHASE/'cases.json').read_text())['cases']
    rows=[]
    for case in matrix:
        if not case['id'].startswith('shape-'):
            continue
        uses=case['source_uses']
        unique={json.dumps(u['parameters'],sort_keys=True):u for u in uses}
        selected={}
        for field in ['data1','data2']:
            ordered=sorted(unique.values(),key=lambda u:s.scalar(u['parameters'].get(field,0),100))
            for label,u in [(field+'-min',ordered[0]),(field+'-max',ordered[-1])]:
                selected.setdefault(json.dumps(u['parameters'],sort_keys=True),(label,u))
        for label,u in selected.values():
            params={k:s.scalar(v,100) for k,v in u['parameters'].items()}
            rows.append(dict(id=case['id']+'-'+label,kind='shape',parameters=params,
                             source_spell=u['spell'],source_hero=u['hero']))
    for typ in [2,8,3,6,5,4,9,1,15,7,13,14]:
        for mode in ['clear','unit','building','terrain']:
            rows.append(dict(id='bullet-%s-%s'%(typ,mode),kind='bullet',bullet_type=typ,mode=mode))
    for mode in ['moving','removed']:
        rows.append(dict(id='guided-'+mode,kind='bullet',bullet_type=1,mode=mode))
    for variant in ['LEAP','LEAP1','TELR','knockup','knockback']:
        for wall in [False,True]:
            rows.append(dict(id=variant+('-wall' if wall else '-clear'),kind='expression',variant=variant,wall=wall))
    rows += [dict(id='teleport-'+mode,kind='teleport',mode=mode) for mode in ['clear','wall']]
    rows += [dict(id='trigger-'+mode,kind='trigger',mode=mode) for mode in ['circle','polygon','unit']]
    rows += [dict(id='sight-'+mode,kind='sight',mode=mode) for mode in ['invisible','true','share','spot']]
    rows += [dict(id='path-'+mode,kind='path',mode=mode) for mode in ['position','unit','wall','crowding']]
    rows += [dict(id='fly-'+mode,kind='fly',mode=mode) for mode in ['ground','flying']]
    return rows
