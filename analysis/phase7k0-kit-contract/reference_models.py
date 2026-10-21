"""Independent arithmetic candidates. No oracle reads or recorded-output lookup."""
import math
import struct


def f32(v):
    return struct.unpack('<f',struct.pack('<f',v))[0]


def bullet(info,mode,count,fixture=None):
    fixture=fixture or {}
    typ=info['type']
    if typ==13 or mode=='terrain':
        return None
    x,z=f32(info['x']),f32(info['z'])
    start=(x,z)
    target=[f32(info['target_x']),f32(info['target_y'])]
    if info['target_id'] and typ in [1,3,5,8,14]:
        target=[f32(x+60),f32(z+fixture.get('target_offset_z',0))]
    v=f32(f32(info['speed'])/30.)
    initial_v=v
    end_v=f32(info['dx']/30.) if typ in [5,6] else v
    acc=f32(f32(end_v*end_v-v*v)/f32(2*info['dz'])) if typ in [5,6] else 0.
    stopped=False
    rows=[]
    hits=set()
    theta=None
    direction=dict(x=0. if typ in [4,9] else 1.,y=0.)
    if typ==15:
        chord=math.hypot(target[0]-x,target[1]-z)
        radius=info['dheight']
        half=math.sqrt(radius*radius-chord*chord/4)
        center=((x+target[0])/2,(z+target[1])/2-half)
        theta=math.atan2(z-center[1],x-center[0])
        arc=2*math.asin(chord/(2*radius))
        steps=int(arc*radius/(info['speed']/30))
        angle_step=arc/steps
    for i in range(count):
        previous=(x,z)
        if mode=='moving' and i>=5:
            target[1]=f32(target[1]+f32(36/30))
        y=info['height']
        if not stopped:
            if mode=='removed' and i>=5:
                stopped=True
            elif typ in [4,9]:
                u=min(i*info['speed']/30./info['dx'],1.)
                x=f32(start[0]+(target[0]-start[0])*u)
                z=f32(start[1]+(target[1]-start[1])*u)
                y=f32(info['height']*(1-u)**2+2*info['dheight']*u*(1-u)+info['target_height']*u*u)
                stopped=u>=1.
            elif typ==15:
                a=theta-angle_step*min(i+1,steps)
                x=f32(center[0]+info['dheight']*math.cos(a))
                z=f32(center[1]+info['dheight']*math.sin(a))
                stopped=i+1>=steps
            else:
                if typ==14:
                    d=f32(math.hypot(f32(target[0]-x),f32(target[1]-z)))
                    acceleration=f32(f32(int(info['dx'])//100)/30/30)
                    delta=f32(f32(v*f32(v+v))/d) if d>v else 0.
                    v=min(f32(info['dz']/30),f32(v+max(acceleration,delta)))
                if typ in [5,6]:
                    v=f32(v+acc)
                    v=max(v,end_v) if acc<0 else min(v,end_v)
                dx,dz=f32(target[0]-x),f32(target[1]-z)
                distance=f32(math.sqrt(f32(f32(dx*dx)+f32(dz*dz))))
                if distance<=v:
                    if typ==8 and distance:
                        x=f32(x+f32(f32(dx/distance)*v));z=f32(z+f32(f32(dz/distance)*v))
                    else:x,z=target
                    stopped=True
                elif distance:
                    x=f32(x+f32(f32(dx/distance)*v));z=f32(z+f32(f32(dz/distance)*v))
                    if typ==7 and i==0:x=f32(x+f32(initial_v/10))
        events=dict(stop_bullets=[dict(id=info['id'],status=1)] if stopped else [],collide_bullets=[],obstacle_bullets=[])
        if mode in ['unit','building','moving','removed'] and typ!=8:
            targets=[] if mode=='removed' and i>=5 else [(900002,target[0] if info['target_id'] and typ in [1,3,5,8] else start[0]+60,target[1] if info['target_id'] and typ in [1,3,5,8] else f32(start[1]+fixture.get('target_offset_z',0)),5.5)]
            if mode=='building':targets.append((990000,start[0]+30,start[1],5.))
            for guid,tx,tz,radius in targets:
                if guid in hits:continue
                if abs(tz-z)<=info['check_width']+radius and abs(tx-x)<=info['check_length']+radius:
                    hits.add(guid)
                    events['collide_bullets'].append(dict(id=info['id'],collide_list=[guid]))
        delta=(f32(x-previous[0]),f32(z-previous[1]))
        length=f32(math.sqrt(f32(f32(delta[0]*delta[0])+f32(delta[1]*delta[1]))))
        if length and typ in [4,9,15]:direction=dict(x=f32(delta[0]/length),y=f32(delta[1]/length))
        elif length:direction=dict(x=f32(delta[0]/length),y=f32(delta[1]/length))
        if typ==8 or (typ==9 and mode!='clear' and not stopped):direction=dict(x=0.,y=0.)
        rows.append(dict(position=dict(x=x,y=y,z=z),status=1 if stopped else 0,events=events,
            direction=direction.copy(),speed=f32(angle_step) if typ==15 else v))
    return rows


def expression(variant,count):
    distance=0. if variant=='knockup' else 60.
    height=15. if variant=='knockup' else 0.
    out=[]
    for i in range(count):
        elapsed=(i+1)*1000//30
        t=min((elapsed//33)*33/1000.,1.)
        out.append(dict(x=f32(-320+distance*t),y=f32(4*height*t-4*height*t*t),z=-350.))
    return out


def clear_path(mode,count):
    if mode not in ['position','unit','crowding']:return None
    x=f32(-320.)
    target=f32(-260. if mode=='unit' else -240.)
    threshold=10. if mode=='unit' else 1.
    step=f32(36/30)
    rows=[]
    for i in range(count):
        if target-x>=threshold:x=f32(x+step)
        rows.append(dict(x=x,y=0.,z=-350.))
    return rows


def shape_members(case,grid=None):
    p=case['input']['parameters'];typ=p.get('type',1)
    a,b=p.get('data1',10.),p.get('data2',0.)
    if case['frames'][0].get('source_guard_skipped'):return []
    if not case['input'].get('preserve_sign'):a,b=abs(a),abs(b)
    points=[(900002,60.,0.)]+[(r['id'],r['x'],r['z']) for r in case['points']]
    chosen=[]
    for guid,x,z in points:
        x,z=f32(x-320)+320,f32(z-350)+350
        if grid is not None and grid.index(x-320,z-350) is None:continue
        radius=5.5
        distance=math.hypot(x,z)
        if typ==3:
            inside=abs(x-a/2)<=a/2+radius and abs(z)<=b/2+radius
        elif typ==4:
            inside=distance<=a+radius and distance>=b-radius
        elif typ==2:
            angle=b/360*math.pi
            inside=abs(math.atan2(z,x))<=angle and distance<=a+radius
        else:inside=distance<=a+radius
        if inside:chosen.append(guid)
    return sorted(chosen)


def nearest(grid,x,z,radius):
    index=grid.index(x,z)
    if index is None:return None
    if not grid.cells[index]&255:return dict(x=x,z=z)
    iz,ix=divmod(index,grid.width)
    for r in range(1,int(radius/grid.cell_size)+1):
        left,right=max(ix-r,0),min(ix+r,grid.width-1)
        top,bottom=max(iz-r,0),min(iz+r,grid.height-1)
        ring=([(cx,top) for cx in range(left,right+1)]+
              [(cx,bottom) for cx in range(left,right+1)]+
              [(left,cz) for cz in range(top+1,bottom)]+
              [(right,cz) for cz in range(top+1,bottom)])
        for cx,cz in ring:
            if not grid.cells[cz*grid.width+cx]&255:
                px,pz=grid.center(cz*grid.width+cx)
                return dict(x=px,z=pz)
    return None


def trigger(mode,count):
    positions=clear_path('position',count)
    previous=False;out=[]
    center=-260. if mode=='unit' else -290.
    radius=15.5 if mode=='unit' else 10.
    for p in positions:
        inside=abs(p['x']-center)<=radius
        changes=[]
        if inside!=previous:
            changes=[dict(id=920001,enter=[900001] if inside else [],leave=[] if inside else [900001])]
        out.append(dict(events=dict(triggers=changes),members=[900001] if inside else []))
        previous=inside
    return out


def ray(grid,start,end,inverse=False):
    distance=math.hypot(end[0]-start[0],end[1]-start[1])
    if not distance:return dict(x=end[0],z=end[1])
    steps=max(1,int(distance/grid.cell_size*4))
    origin,dest=(end,start) if inverse else (start,end)
    last=origin
    for i in range(steps+1):
        p=(origin[0]+(dest[0]-origin[0])*i/steps,origin[1]+(dest[1]-origin[1])*i/steps)
        clear=grid.clear(*p)
        if inverse and clear:
            index=grid.index(*p);x,z=grid.center(index)
            return dict(x=x,z=z)
        if not inverse and not clear:
            index=grid.index(*last)
            if index is None:return dict(x=last[0],z=last[1])
            x,z=grid.center(index);return dict(x=x,z=z)
        last=p
    return dict(x=end[0],z=end[1])


def resolve_destination(case,grid):
    start=case.get('start',[-320.,-350.]);variant=case['variant']
    distance=0. if variant=='knockup' else case.get('distance',60.)
    end=[start[0]+distance,start[1]]
    if not case.get('terrain'):return dict(x=end[0],z=end[1])
    if variant=='knockback':return ray(grid,start,end)
    if not grid.clear(*end):
        if variant=='LEAP':return ray(grid,start,end,True)
        if variant=='LEAP1':return nearest(grid,*end,50.) or ray(grid,start,end,True)
        if variant=='TELR':
            extra=distance/.7-distance
            revert=[end[0]+extra*.5,end[1]]
            if not grid.clear(*revert):revert=[end[0]+extra,end[1]]
            if not grid.clear(*revert):return ray(grid,start,end)
            return ray(grid,revert,start)
    return dict(x=end[0],z=end[1])


def expression_case(case,count,grid):
    start=case.get('start',[-320.,-350.]);end=resolve_destination(case,grid)
    height=15. if case['variant']=='knockup' else 0.
    frames=[]
    for i in range(count):
        elapsed=(i+1)*1000//30
        t=min(elapsed//33*33/1000.,1.)
        p=dict(x=f32(start[0]+(end['x']-start[0])*t),y=f32(4*height*t*(1-t)),
               z=f32(start[1]+(end['z']-start[1])*t))
        events=[]
        if i==0:events.append(dict(type=5,speed=2,x1=start[0],z1=start[1]))
        if i<=30:events.append(dict(type=5,speed=3,x1=p['x'],z1=p['z']))
        if i==30:events.append(dict(type=5,speed=6,x1=p['x'],z1=p['z']))
        frames.append(dict(position=p,events=events))
    return end,frames


def grid_path(grid,start,end,count):
    """Source-model candidate: ordinary eight-neighbour A*, with no native tie claim."""
    import heapq
    origin,goal=grid.index(*start),grid.index(*end)
    if origin is None or goal is None or not grid.clear(*end):return None
    fringe=[(0,origin)];costs={origin:0};parents={}
    while fringe:
        _,cur=heapq.heappop(fringe)
        if cur==goal:break
        z,x=divmod(cur,grid.width)
        for dx,dz in [(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1),(-1,0)]:
            nx,nz=x+dx,z+dz
            if not (0<=nx<grid.width and 0<=nz<grid.height):continue
            nxt=nz*grid.width+nx
            if grid.cells[nxt]&240:continue
            if dx and dz and (grid.cells[z*grid.width+nx]|grid.cells[nz*grid.width+x])&240:continue
            cost=costs[cur]+(14 if dx and dz else 10)
            if cost>=costs.get(nxt,math.inf):continue
            costs[nxt]=cost;parents[nxt]=cur
            gz,gx=divmod(goal,grid.width)
            heapq.heappush(fringe,(cost+10*max(abs(gx-nx),abs(gz-nz)),nxt))
    if goal not in costs:return None
    route=[goal]
    while route[-1]!=origin:route.append(parents[route[-1]])
    points=[grid.center(i) for i in reversed(route[:-1])]+[end]
    p=list(start);out=[]
    for _ in range(count):
        budget=f32(36/30)
        while points and budget>0:
            dx,dz=points[0][0]-p[0],points[0][1]-p[1];d=math.hypot(dx,dz)
            if d<=budget:p=list(points.pop(0));budget-=d
            else:p=[f32(p[0]+dx/d*budget),f32(p[1]+dz/d*budget)];budget=0
        out.append(dict(x=p[0],y=0.,z=p[1]))
    return out


def visibility(mode,count):
    # Refresh the 100 ms sight cache on the first completed mapper update interval.
    elapsed=0;cached=False;next_refresh=100;out=[]
    for i in range(count):
        elapsed=(i+1)*1000//30
        invisible=3<=i<12
        if elapsed>=next_refresh:
            cached=not invisible or (mode=='true' and i>=7)
            next_refresh+=100
        if invisible and not (mode=='true' and i>=7):cached=False
        if i>=12:cached=True
        out.append(dict(invisible=invisible,sight={'0':False,'1':cached,'2':True}))
    return out
