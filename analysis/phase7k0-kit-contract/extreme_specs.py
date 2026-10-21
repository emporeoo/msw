"""Measure literal extremes and declared distance-domain extremes without abs coercion."""
import json
from phase import PHASE
import source as s


def cases():
    out=[]
    for case in json.loads((PHASE/'cases.json').read_text())['cases']:
        if not case['id'].startswith('shape-'):continue
        choices=[]
        for u in case['source_uses']:
            for distance in [0,1,100,1000]:
                p={k:s.scalar(v,distance) for k,v in u['parameters'].items()}
                choices.append((p,u,distance))
        selected={}
        for field in ['data1','data2']:
            ordered=sorted(choices,key=lambda x:x[0].get(field,0))
            for edge,row in [('min',ordered[0]),('max',ordered[-1])]:
                key=json.dumps(row[0],sort_keys=True)
                selected.setdefault(key,(field+'-'+edge,row))
        for label,(params,u,distance) in selected.values():
            out.append(dict(id='domain-'+case['id']+'-'+label,kind='shape',parameters=params,
                            source_hero=u['hero'],source_spell=u['spell'],distance_argument=distance,
                            preserve_sign=True))
    return out
