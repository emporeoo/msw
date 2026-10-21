def _phase7k0_native():
    import mapper, json, game3d, os, traceback, math
    buildings = __BUILDINGS__
    cases = __NATIVE_CASES__
    result = dict(cases=[],errors=[],run_env=0,fps=30,repetitions=2)
    def create():
        if not mapper.Create('', '5v5_marvel', 0):
            raise ValueError('mapper create failed')
        mapper.SetFPS(30)
        mapper.SetObstacleTable({(0,12):0,(1,13):0})
        mapper.SetUseWorldCoor(False)
        mapper.SetRunEnv(mapper.RUN_ENV_SERVER)
        mapper.SetMessageMode(mapper.MESSAGE_REMOTE)
        mapper.EnableSightMap(True,True)
        config=mapper.GetCommonConfiguration()
        config.update(sight_map_update_interval_main=100,sight_map_update_interval_secondary=100,
            sight_fade_away_time=350,sight_height_threshold=12,min_hierarchy_search_distance=250.,grass_as_sight_blocker=True)
        mapper.ApplyCommonConfiguration(config)
        mapper.CreateSubTile(3,0,0,0,0.,'5v5_marvel_inquanshui',0.)
        mapper.SetObstacleTableByTile(3,{(0,12):0,(1,13):0})
        for building in buildings:
            info=dict(building['mapper'])
            info['shape']=mapper.SHAPE_CIRCLE if info['shape']=='circle' else mapper.SHAPE_OBB
            mapper.AddBuilding(info)
    def add(guid,faction,x,z,hero=True):
        ret=mapper.AddUnit(dict(id=guid,faction=faction,x=float(x),z=float(z),radius=2.,model_radius=5.5,
            sight_day=135.,sight_night=135.,o=0.,speed=36.,priority=0 if hero else 2,
            map_class=0 if faction==1 else 1,obstacle_class=10 if faction==1 else 11,
            flying=False,steering_speed=999.,walkable_angle=999.,enable_portal=hero,tile_id=0))
        if hero:
            mapper.SetNoObstacle(guid,True)
        return ret
    def pos(guid):
        p=mapper.GetCurrentPositionInfo(guid)
        return dict(p) if p else p
    def wall(radius):
        return mapper.AddBuilding(dict(id=990000,faction=0,x=-290.,z=-350.,o=0.,
            shape=mapper.SHAPE_CIRCLE,radius=radius,model_radius=radius,
            obstacle_class=12,unobstructed_sight=False,tile_id=0))
    def step(index):
        mapper.Update(((index+1)*1000//30)-(index*1000//30))
    def moves():
        v={str(f):[dict(r) for r in mapper.GetAllMovementInfo(f)] for f in [0,1,2]}
        mapper.CleanupMovementInfoPool()
        return v
    for repetition in range(2):
        for case in cases:
            row=dict(id=case['id'],repetition=repetition,input=case,frames=[],returns={})
            try:
                create()
                kind=case['kind']
                x,z=case.get('start',[-320.,-350.])
                row['returns']['add_source']=add(900001,1,x,z)
                row['returns']['add_target']=add(900002,2,x+60,z)
                if kind=='shape':
                    p=case['parameters'];typ=p.get('type',1)
                    a=p.get('data1',10.);b=p.get('data2',0.);c=p.get('data3',0.)
                    flags={1:mapper.AGGREGATE_CIRCLE,2:mapper.AGGREGATE_FAN,3:mapper.AGGREGATE_RECTANGLE,4:mapper.AGGREGATE_RING}[typ]
                    a=float(a);b=float(b);c=float(c)
                    offsets=[(0.,0.),(a-0.001,0.),(a,0.),(a+0.001,0.),(0.,a),(a*.5,a*.5),(-a*.5,0.)]
                    if case.get('boundary'):
                        offsets += [(sign*r,0.) for sign in [-1,1] for r in [a+5.499,a+5.5,a+5.501,b-5.501,b-5.5,b-5.499]]
                        offsets += [(a*.5,r) for r in [b*.5+5.499,b*.5+5.5,b*.5+5.501]]
                        offsets += [(20*math.cos(theta),20*math.sin(theta)) for theta in [.5235,.5236,.5237,1.0471,1.0472,1.0473]]
                    for i,(dx,dz) in enumerate(offsets):add(901000+i,2,x+dx,z+dz)
                    row['parameters_native']=[a,b,c]
                    row['points']=[dict(id=901000+i,x=dx,z=dz) for i,(dx,dz) in enumerate(offsets)]
                    for extra in [0,mapper.AGGREGATE_MODEL_RADIUS]:
                        flag=15|mapper.AGGREGATE_DIST_SORT|mapper.AGGREGATE_FACTION_HOSTILE|flags|extra
                        if typ==2:args=(x,z,a,0.,b/360.*math.pi,900001,flag)
                        elif typ==3:args=(x+a*.5,z,a*.5,b*.5,0.,900001,flag)
                        elif typ==4:args=(x,z,a,b,0.,900001,flag)
                        else:args=(x,z,a,0.,0.,900001,flag)
                        row['frames'].append(dict(frame=0,model_radius=bool(extra),source_guard_skipped=typ==3 and a<.001,members=[] if typ==3 and a<.001 else list(mapper.Aggregate(*args))))
                elif kind=='bullet':
                    mode=case['mode']
                    if mode=='building':
                        row['returns']['wall']=wall(5.)
                    if mode=='terrain':
                        mapper.SimpleTransport(900001,-495.,-519.,0.)
                        mapper.SimpleTransport(900002,-575.,-519.,0.)
                        x,z=-495.,-519.
                    target=900002 if case['bullet_type'] in [1,3,5,8,9] else 0
                    info=dict(id=910001,source_id=900001,faction=1,type=case['bullet_type'],
                        aggregate_type=15|mapper.AGGREGATE_FACTION_HOSTILE,speed=100.,check_width=4.,
                        block_range=0.,x=x,z=z,height=mapper.GetHeight(x,z),target_x=x+100.,target_y=z,
                        target_height=mapper.GetHeight(x+100,z),bullet_flag=1 if mode=='clear' else 31,
                        sight_day=0.,sight_night=0.,target_id=target,dx=1.,dz=0.,dheight=0.,
                        check_stop_len=0.,check_length=5.)
                    typ=case['bullet_type']
                    if typ in [5,6]:info.update(dx=50.,dz=100.)
                    if typ in [4,9]:info.update(dx=100.,dz=0.,dheight=10.)
                    if typ==15:info.update(dx=1.,dz=0.,dheight=60.)
                    if typ==13:
                        info.update(dx=100.,dz=0.,dheight=0.,track_path=__TRACK_PATH__)
                    if typ==14:
                        info.update(target_id=900002,target_x=1.,target_y=0.,dx=20000.,dz=200.,dheight=0.)
                    if mode=='terrain':info.update(target_x=x-100.,target_y=z,bullet_flag=95)
                    row['registration']=info
                    row['returns']['add_bullet']=mapper.AddBullet(info)
                    for frame in range(125):
                        if mode=='moving' and frame==5:row['returns']['target_move']=mapper.MoveTo(900002,x+60,z+40)
                        if mode=='removed' and frame==5:row['returns']['target_remove']=mapper.RemoveUnit(900002)
                        step(frame)
                        row['frames'].append(dict(frame=frame,position=mapper.GetBulletPos(910001),
                            speed=mapper.GetBulletSpeed(910001),direction=mapper.GetBulletMoveDir(910001),
                            status=mapper.GetBulletStatus(910001),events=mapper.GetAllBulletInfo()))
                        moves()
                elif kind=='expression':
                    if case['wall'] and not case.get('terrain'):
                        row['returns']['wall']=wall(5.)
                    variant=case['variant'];distance=0. if variant=='knockup' else case.get('distance',60.)
                    height=15. if variant=='knockup' else 0.
                    if case.get('terrain'):
                        dst=dict(x=x+distance,z=z)
                        row['requested_destination']=dst.copy()
                        row['destination_obstacle']=mapper.IsObstacle2(900001,dst['x'],dst['z'])
                        if variant=='knockback':
                            dst=mapper.RayCastByPos(x,z,dst['x'],dst['z'],900001)
                        elif row['destination_obstacle']:
                            if variant=='LEAP':dst=mapper.RayCastInverse(x,z,dst['x'],dst['z'],900001)
                            elif variant=='LEAP1':dst=mapper.GetNearestPoint2(900001,dst['x'],dst['z'],50.) or mapper.RayCastInverse(x,z,dst['x'],dst['z'],900001)
                            elif variant=='TELR':
                                hit=mapper.RayCast(x,z,0.,900001)
                                extra=distance/.7-distance
                                rx=x+distance+extra*.5
                                if mapper.IsObstacle(rx,z):rx=x+distance+extra
                                if mapper.IsObstacle(rx,z):dst=hit
                                else:dst=mapper.RayCast(rx,z,math.pi,900001)
                        row['resolved_destination']=dst
                        distance=math.sqrt((dst['x']-x)**2+(dst['z']-z)**2)
                        row['orientation']=math.atan2(dst['z']-z,dst['x']-x)
                    expression_x='%s*t'%distance
                    expression_z='%s*t-%s*t*t'%(4*height,4*height)
                    row['expressions']=[expression_x,'0',expression_z]
                    row['returns']['translate']=mapper.TranslateByExpression(900001,1.,row.get('orientation',0.),expression_x,'0',expression_z,
                        mapper.SMV_DYNAMIC if case['wall'] else mapper.SMV_TERRAIN,True)
                    for frame in range(38):
                        step(frame)
                        row['frames'].append(dict(frame=frame,position=pos(900001),records=moves()))
                elif kind=='teleport':
                    if case['mode']=='wall' and not case.get('terrain'):
                        row['returns']['wall']=wall(5.)
                    for offset in case.get('offsets',[0.,25.,30.,35.,40.,100.]):
                        row['frames'].append(dict(frame=0,query=[x+offset,z],obstacle=mapper.IsObstacle(x+offset,z),
                            obstacle2=mapper.IsObstacle2(900001,x+offset,z),nearest=mapper.GetNearestPoint2(900001,x+offset,z,20.)))
                elif kind=='trigger':
                    mode=case['mode']
                    info=dict(id=920001,type=mapper.GADGET_TRIGGER,r=10,int_param2=0,obs=[dict(x=x+30,z=z)])
                    if mode=='polygon':info.update(r=0,obs=[dict(x=x+20,z=z-10),dict(x=x+40,z=z-10),dict(x=x+40,z=z+10),dict(x=x+20,z=z+10)])
                    if mode=='unit':info.update(type=mapper.GADGET_TRIGGER_UNIT,int_param=900002,r=10,sub_type=0)
                    row['returns']['trigger']=mapper.AddGadgets(info)
                    row['returns']['move']=mapper.MoveTo(900001,x+80,z)
                    for frame in range(85):
                        step(frame)
                        row['frames'].append(dict(frame=frame,position=pos(900001),events=mapper.UpdateTrigger(),members=list(mapper.GetTriggerInfo(920001))))
                        moves()
                elif kind=='sight':
                    mode=case['mode']
                    for frame in range(18):
                        if frame==3:row['returns']['invisible']=mapper.SetInvisible(900002,True)
                        if frame==7 and mode=='true':row['returns']['true']=mapper.SetTrueSight(900001,True)
                        if frame==7 and mode=='share':row['returns']['share']=mapper.SetSightShare(900002,1)
                        if frame==7 and mode=='spot':row['returns']['spot']=mapper.AddSightSpot(900002,1,100.,True,200,930001)
                        if frame==12:row['returns']['visible']=mapper.SetInvisible(900002,False)
                        step(frame)
                        row['frames'].append(dict(frame=frame,invisible=mapper.IsInvisible(900002),
                            sight={str(f):mapper.IsInSightOfByFaction(f,900002) for f in [0,1,2]}))
                        moves()
                elif kind in ['path','fly']:
                    mode=case['mode']
                    if mode in ['wall','ground','flying'] and not case.get('terrain'):
                        row['returns']['wall']=wall(10.)
                    if mode=='crowding':
                        for i in range(5):add(902000+i,1,x+20+i*6,z)
                    if kind=='fly' and not case.get('terrain'):
                        mapper.SimpleTransport(900001,-495.,-519.,0.)
                        x,z=-495.,-519.
                    if mode=='flying':
                        row['returns']['create_fly_tile']=mapper.CreateSubTile(2,0,0,0,0.,'5v5_marvel_wuzhudang',0.)
                        mapper.SetHeightOffset(2,1.)
                        mapper.SetObstacleTableByTile(2,{(0,12):0,(1,13):0})
                        row['returns']['fly']=mapper.SetParentTile(900001,2,x,z,0.)
                    if mode=='unit':
                        row['returns']['move']=mapper.PathFollowing(900001,900002,10.)
                    elif kind=='fly':
                        row['returns']['move']=mapper.MoveTo(900001,x+case.get('distance',-80),z)
                    else:
                        row['returns']['move']=mapper.MoveTo(900001,x+80,z)
                    for frame in range(100):
                        step(frame)
                        row['frames'].append(dict(frame=frame,position=pos(900001),records=moves()))
                result['cases'].append(row)
            except Exception:
                row['error']=traceback.format_exc()
                result['errors'].append(row)
            finally:
                try:mapper.Terminate()
                except Exception:pass
    with open(os.path.join(game3d.get_doc_dir(),'phase7k0-extremes.json'),'w') as stream:
        stream.write(json.dumps(result,default=repr))
    print('PHASE7K0_EXTREMES_DONE %s %s'%(len(result['cases']),len(result['errors'])))
_phase7k0_native()
