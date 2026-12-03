"""Frozen full force forecasts from source arithmetic and measured circle grid."""
import math
from force_model_v5 import destination, expression
from terrain_model_v4 import RootTerrain
from circle_grid_v6 import with_circles
from server.combat_gateway.collision import f32, native_sincos


def py2float(value):
    text = format(value, '.12g')
    return text if '.' in text or 'e' in text else text+'.0'


def forecast(spec, terrain):
    start, requested, target, branch, decision = destination(spec, terrain)
    e = expression(start,target,spec)
    duration = e['duration']
    distance = math.sqrt((target[0]-start[0])**2+(target[2]-start[2])**2)
    speed = 2*(distance/duration)/(spec['speed_rate']+1)
    acceleration = (speed*spec['speed_rate']-speed)/duration
    e.update(start_speed=speed,acceleration=acceleration,
             x='(%s) * t + (%s) * t * t / 2'%(py2float(speed),py2float(acceleration)),
             y='0',z='0 + (%s) * t + (%s) * t * t'%(py2float(e['height_speed']),py2float(e['height_acc']*.5-1./10000.)),
             type=24,reset_height=True)
    co, si = native_sincos(e['orientation'])
    frames=[]
    for frame in range(18):
        t=min(((frame+1)*1000//30)//33*33/1000.,duration)
        distance=speed*t+acceleration*t*t/2
        x,z=f32(start[0]+f32(distance*co)),f32(start[2]+f32(distance*si))
        height=terrain.sample(x,z)
        vertical=e['height_speed']*t+(e['height_acc']*.5-1./10000.)*t*t
        y=height if frame>=12 else max(height,f32(start[1]+vertical))
        codes=([2] if frame==0 else [])+([3] if frame<=12 else [])+([6] if frame==12 else [])
        records=[]
        for code in codes:
            px,pz=(start[0],start[2]) if code==2 else (x,z)
            records.append(dict(type=5,speed=code,id=900001,guid=0,x1=px,z1=pz,x2=0.,z2=0.,x3=0.,z3=0.))
        frames.append(dict(frame=frame,x=x,y=y,z=z,terrain=height,records=records))
    return dict(input=spec,start=start,requested=requested,resolved=target,branch=branch,
                branch_arithmetic=decision,expression=e,frames=frames)


def terrain(buildings):
    model=RootTerrain()
    model.grid=with_circles(model.grid,buildings)
    return model
