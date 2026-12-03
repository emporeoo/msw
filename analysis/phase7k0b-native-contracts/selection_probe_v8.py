def _phase7k0b_selection_v8():
    import mapper, game3d, json, os, traceback
    buildings = __BUILDINGS__
    result = dict(version=8, run_env=mapper.RUN_ENV_SERVER, fps=30, repetitions=2,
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
    def where(gid):
        info = mapper.GetCurrentPositionInfo(gid)
        return [info['x'],info['z']]
    def query(center,radius):
        flags = 15|mapper.AGGREGATE_FACTION_HOSTILE|mapper.AGGREGATE_CIRCLE
        args = [center[0],center[1],radius,0.,0.,900001]
        return dict(unsorted=list(mapper.Aggregate(*(args+[flags]))),
                    sorted=list(mapper.Aggregate(*(args+[flags|mapper.AGGREGATE_DIST_SORT]))))
    specs = __SPECS__
    for repetition in range(2):
        for spec in specs:
            row = dict(input=spec,repetition=repetition,returns={},queries=[],positions={})
            try:
                create(spec.get('reverse',False))
                center = spec['center']
                row['returns']['source'] = add(900001,1,center[0],center[1])
                for gid,x,z in spec['units']:
                    row['returns'][str(gid)] = add(gid,2,x,z)
                if spec['kind']=='moveto':
                    for gid,x,z in spec['moves']:
                        row['returns']['move-%s'%gid] = mapper.MoveTo(gid,x,z)
                    for frame in range(spec['frames']):
                        step(frame)
                        row['positions'][str(frame)] = dict((str(g),where(g)) for g,x,z in spec['moves'])
                        row['queries'].append(dict(frame=frame,**query(center,spec['radius'])))
                elif spec['kind']=='transport':
                    for gid,x,z in spec['moves']:
                        row['returns']['transport-%s'%gid] = mapper.SimpleTransport(gid,x,z,0.)
                    row['positions']['before-update'] = dict((str(g),where(g)) for g,x,z in spec['moves'])
                    row['queries'].append(dict(frame=-1,**query(center,spec['radius'])))
                    for frame in range(3):
                        step(frame)
                        row['positions'][str(frame)] = dict((str(g),where(g)) for g,x,z in spec['moves'])
                        row['queries'].append(dict(frame=frame,**query(center,spec['radius'])))
                else:
                    row['positions']['registered'] = dict((str(g),where(g)) for g,x,z in spec['units'])
                    row['queries'].append(dict(frame=-1,**query(center,spec['radius'])))
                result['cases'].append(row)
            except Exception:
                row['error']=traceback.format_exc();result['errors'].append(row)
            finally:
                try:mapper.Terminate()
                except Exception:pass
    with open(os.path.join(game3d.get_doc_dir(),'phase7k0-b-selection-v8.json'),'w') as stream:
        stream.write(json.dumps(result,default=repr))
    print('PHASE7K0B_SELECTION_V8_DONE %s %s'%(len(result['cases']),len(result['errors'])))
_phase7k0b_selection_v8()
