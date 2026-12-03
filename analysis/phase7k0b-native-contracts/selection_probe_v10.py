def _phase7k0b_selection_v10():
    import mapper, game3d, json, os, traceback
    buildings = __BUILDINGS__
    result = dict(version=10, run_env=mapper.RUN_ENV_SERVER, fps=30, repetitions=2,
                  native_sha256='63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f',
                  cases=[], errors=[])
    def create():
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
        for building in buildings:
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
    kinds = dict(circle=mapper.AGGREGATE_CIRCLE,rectangle=mapper.AGGREGATE_RECTANGLE,fan=mapper.AGGREGATE_FAN)
    specs = __SPECS__
    for repetition in range(2):
        for spec in specs:
            row = dict(input=spec,repetition=repetition,returns={},frames=[])
            try:
                create()
                live = []
                row['returns']['source'] = add(900001,1,spec['center'][0],spec['center'][1])
                for gid,faction,x,z in spec['units']:
                    row['returns'][str(gid)] = add(gid,faction,x,z)
                    live.append(gid)
                for index,frame in enumerate(spec['frames']):
                    for n,action in enumerate(frame['actions']):
                        key = '%d-%d-%s'%(index,n,action[0])
                        if action[0]=='transport':
                            row['returns'][key] = mapper.SimpleTransport(action[1],action[2],action[3],0.)
                        elif action[0]=='moveto':
                            row['returns'][key] = mapper.MoveTo(action[1],action[2],action[3])
                        elif action[0]=='remove':
                            row['returns'][key] = mapper.RemoveUnit(action[1])
                            live.remove(action[1])
                        else:
                            row['returns'][key] = add(action[1],action[2],action[3],action[4])
                            live.append(action[1])
                    mapper.Update(((index+1)*1000//30)-(index*1000//30))
                    mapper.CleanupMovementInfoPool()
                    positions = {}
                    for gid in live:
                        info = mapper.GetCurrentPositionInfo(gid)
                        positions[str(gid)] = [info['x'],info['z']]
                    queries = []
                    for q in frame['queries']:
                        for mode in [mapper.AGGREGATE_FACTION_FRIENDLY,mapper.AGGREGATE_FACTION_BOTH]:
                            flags = 15|mode|kinds[q[0]]|mapper.AGGREGATE_DIST_SORT
                            queries.append(dict(members=list(mapper.Aggregate(q[1],q[2],q[3],q[4],q[5],900001,flags))))
                    row['frames'].append(dict(positions=positions,queries=queries))
                result['cases'].append(row)
            except Exception:
                row['error']=traceback.format_exc();result['errors'].append(row)
            finally:
                try:mapper.Terminate()
                except Exception:pass
    with open(os.path.join(game3d.get_doc_dir(),'phase7k0-b-selection-v10.json'),'w') as stream:
        stream.write(json.dumps(result,default=repr))
    print('PHASE7K0B_SELECTION_V10_DONE %s %s'%(len(result['cases']),len(result['errors'])))
_phase7k0b_selection_v10()
