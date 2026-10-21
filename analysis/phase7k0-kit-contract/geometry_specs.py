"""Supplemental cases use real map terrain and source-defined landing branches."""
def cases():
    rows=[]
    for fixture,start in [('A',[-2.,-146.]),('B',[-114.,-126.])]:
        for variant in ['LEAP','LEAP1','TELR','knockback','knockup']:
            for distance in [60.,100.]:
                rows.append(dict(id='terrain-%s-%s-%s'%(fixture,variant,int(distance)),kind='expression',
                    start=start,variant=variant,distance=distance,wall=variant=='knockback',terrain=True))
        rows.append(dict(id='terrain-'+fixture+'-teleport',kind='teleport',start=start,mode='wall',terrain=True,
                         offsets=[0.,36.,40.,44.,60.,64.,68.,80.,100.]))
        for kind,mode in [('path','wall'),('fly','ground'),('fly','flying')]:
            rows.append(dict(id='terrain-'+fixture+'-'+kind+'-'+mode,kind=kind,start=start,
                             mode=mode,terrain=True,distance=100.))
    for typ in [1,2,3,4]:
        rows.append(dict(id='boundary-shape-'+str(typ),kind='shape',boundary=True,
                         parameters=dict(type=typ,data1=30.,data2=60. if typ==2 else 10.)))
    return rows
