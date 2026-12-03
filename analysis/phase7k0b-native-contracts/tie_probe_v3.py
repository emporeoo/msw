def _phase7k0b_shapes():
    import mapper, game3d, math3d, math, json, os, traceback
    buildings = __BUILDINGS__
    result = dict(version=3, run_env=mapper.RUN_ENV_SERVER, fps=30, repetitions=2,
                  native_sha256='63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f',
                  cases=[], errors=[])
    def create(reverse=False):
        if not mapper.Create('', '5v5_marvel', 0):
            raise ValueError('mapper create failed')
        mapper.SetFPS(30)
        mapper.SetObstacleTable({(0,12):0,(1,13):0})
        mapper.SetUseWorldCoor(False)
        mapper.SetRunEnv(mapper.RUN_ENV_SERVER)
        mapper.SetMessageMode(mapper.MESSAGE_REMOTE)
        mapper.EnableSightMap(True,True)
        config = mapper.GetCommonConfiguration()
        config.update(sight_map_update_interval_main=100,sight_map_update_interval_secondary=100,
                      sight_fade_away_time=350,sight_height_threshold=12,
                      min_hierarchy_search_distance=250.,grass_as_sight_blocker=True)
        mapper.ApplyCommonConfiguration(config)
        mapper.CreateSubTile(3,0,0,0,0.,'5v5_marvel_inquanshui',0.)
        mapper.SetObstacleTableByTile(3,{(0,12):0,(1,13):0})
        for building in (list(reversed(buildings)) if reverse else buildings):
            info = dict(building['mapper'])
            info['shape'] = mapper.SHAPE_CIRCLE if info['shape']=='circle' else mapper.SHAPE_OBB
            mapper.AddBuilding(info)
    def add(guid,faction,x,z):
        ret = mapper.AddUnit(dict(id=guid,faction=faction,x=x,z=z,radius=2.,model_radius=5.5,
            sight_day=135.,sight_night=135.,o=0.,speed=36.,priority=0,
            map_class=0 if faction==1 else 1,obstacle_class=10 if faction==1 else 11,
            flying=False,steering_speed=999.,walkable_angle=999.,enable_portal=True,tile_id=0))
        mapper.SetNoObstacle(guid,True)
        return ret
    def step(frame):
        mapper.Update(((frame+1)*1000//30)-(frame*1000//30))
        mapper.CleanupMovementInfoPool()
    specs = [{'id': 'radius-800-normal', 'kind': 'static', 'reverse': False, 'radius': 800.0}, {'id': 'radius-810-normal', 'kind': 'static', 'reverse': False, 'radius': 810.0}, {'id': 'radius-820-normal', 'kind': 'static', 'reverse': False, 'radius': 820.0}, {'id': 'radius-800-reverse', 'kind': 'static', 'reverse': True, 'radius': 800.0}, {'id': 'radius-810-reverse', 'kind': 'static', 'reverse': True, 'radius': 810.0}, {'id': 'radius-820-reverse', 'kind': 'static', 'reverse': True, 'radius': 820.0}]
    for repetition in range(2):
        for spec in specs:
            row = dict(input=spec,repetition=repetition,returns={},queries=[])
            try:
                create(spec.get('reverse',False))
                sx,sz = -320.,-350.
                row['returns']['source'] = add(900001,1,sx,sz)
                base = 15|mapper.AGGREGATE_FACTION_HOSTILE
                if spec['kind'] in ['fan','rectangle']:
                    theta = spec['theta'];c,s = math.cos(theta),math.sin(theta)
                    row['direction'] = [c,s]
                    if spec['kind']=='rectangle':
                        local = [(30.,0.),(0.,0.),(-5.499,0.),(-5.501,0.),(65.499,0.),(65.501,0.),
                                 (30.,15.499),(30.,15.501),(30.,-15.499),(30.,-15.501),(15.,4.),(45.,-3.)]
                        euler = math3d.vector_to_euler(math3d.vector(c,0,s))
                        row['euler_y'] = euler.y
                        args = [sx+c*30,sz+s*30,30.,10.,-euler.y,900001]
                        flags = base|mapper.AGGREGATE_RECTANGLE
                    else:
                        local = [(0.,0.),(35.499,0.),(35.501,0.),(-10.,0.)]
                        for a in [math.pi/6-.0001,math.pi/6+.0001,-math.pi/6-.0001,-math.pi/6+.0001]:
                            local.append((20*math.cos(a),20*math.sin(a)))
                        args = [sx,sz,30.,theta,math.pi/6,900001]
                        flags = base|mapper.AGGREGATE_FAN
                    row['points'] = []
                    for i,(x,z) in enumerate(local):
                        gid = 901000+i;wx,wz = sx+c*x-s*z,sz+s*x+c*z
                        ret = add(gid,2,wx,wz)
                        row['points'].append(dict(id=gid,local=[x,z],requested=[wx,wz],
                            position=dict(mapper.GetCurrentPositionInfo(gid)),add_return=ret))
                    row['args'] = args
                    for sort in [0,mapper.AGGREGATE_DIST_SORT]:
                        row['queries'].append(dict(sorted=bool(sort),flags=flags|sort,
                            members=list(mapper.Aggregate(*(args+[flags|sort])))))
                elif spec['kind'] in ['ties','static']:
                    radius = spec.get('radius',1000.) if spec['kind']=='static' else 30.
                    if spec['kind']=='ties':
                        points = [(20.,0.),(0.,20.),(-20.,0.),(0.,-20.)]
                        row['points'] = []
                        for i in spec['order']:
                            x,z = points[i];gid=spec['ids'][i]
                            row['points'].append(dict(id=gid,x=sx+x,z=sz+z,add_return=add(gid,2,sx+x,sz+z)))
                    row['args'] = [sx,sz,radius,0.,0.,900001]
                    for sort in [0,mapper.AGGREGATE_DIST_SORT]:
                        flags=base|mapper.AGGREGATE_CIRCLE|sort
                        row['queries'].append(dict(sorted=bool(sort),flags=flags,
                            members=list(mapper.Aggregate(*(row['args']+[flags])))))
                else:
                    for gid,dist in [(901001,20.),(901002,60.),(901003,180.)]:
                        row['returns'][str(gid)] = add(gid,2,sx+dist,sz)
                    row['frames'] = []
                    for frame in range(25):
                        if frame==6:row['returns']['invisible']=mapper.SetInvisible(901002,True)
                        if frame==12:row['returns']['true_sight']=mapper.SetTrueSight(900001,True)
                        if frame==18:row['returns']['visible']=mapper.SetInvisible(901002,False)
                        step(frame)
                        flags=base|mapper.AGGREGATE_CIRCLE|mapper.AGGREGATE_DIST_SORT
                        args=[sx,sz,220.,0.,0.,900001]
                        row['frames'].append(dict(frame=frame,
                            without=list(mapper.Aggregate(*(args+[flags]))),
                            with_sight=list(mapper.Aggregate(*(args+[flags|mapper.AGGREGATE_IS_SIGHT]))),
                            faction_sight={str(gid):mapper.IsInSightOfByFaction(1,gid) for gid in [901001,901002,901003]},
                            invisible=mapper.IsInvisible(901002)))
                if spec.get('reinsert'):
                    gid = spec['ids'][spec['order'][0]]
                    row['returns']['remove'] = mapper.RemoveUnit(gid)
                    flags=base|mapper.AGGREGATE_CIRCLE|mapper.AGGREGATE_DIST_SORT
                    row['after_remove']=list(mapper.Aggregate(*(row['args']+[flags])))
                    p=next(p for p in row['points'] if p['id']==gid)
                    row['returns']['reinsert']=add(gid,2,p['x'],p['z'])
                    row['after_reinsert']=list(mapper.Aggregate(*(row['args']+[flags])))
                result['cases'].append(row)
            except Exception:
                row['error']=traceback.format_exc();result['errors'].append(row)
            finally:
                try:mapper.Terminate()
                except Exception:pass
    with open(os.path.join(game3d.get_doc_dir(),'phase7k0-b-ties-v3.json'),'w') as stream:
        stream.write(json.dumps(result,default=repr))
    print('PHASE7K0B_TIES_V3_DONE %s %s'%(len(result['cases']),len(result['errors'])))
_phase7k0b_shapes()
