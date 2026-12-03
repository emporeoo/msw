def _phase7k0b_shapes():
    import mapper, game3d, math3d, math, json, os, traceback
    buildings = __BUILDINGS__
    result = dict(version=4, run_env=mapper.RUN_ENV_SERVER, fps=30, repetitions=2,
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
    def step(frame):
        mapper.Update(((frame+1)*1000//30)-(frame*1000//30))
        mapper.CleanupMovementInfoPool()
    specs = [{'id': 'height-0-0', 'x': -182.0, 'z': -494.0}, {'id': 'height-0-1', 'x': -181.3, 'z': -494.3}, {'id': 'height-0-2', 'x': -183.3, 'z': -492.9}, {'id': 'height-1-0', 'x': 502.0, 'z': 406.0}, {'id': 'height-1-1', 'x': 502.7, 'z': 405.7}, {'id': 'height-1-2', 'x': 500.7, 'z': 407.1}, {'id': 'height-2-0', 'x': 498.0, 'z': 406.0}, {'id': 'height-2-1', 'x': 498.7, 'z': 405.7}, {'id': 'height-2-2', 'x': 496.7, 'z': 407.1}, {'id': 'height-3-0', 'x': -414.0, 'z': -490.0}, {'id': 'height-3-1', 'x': -413.3, 'z': -490.3}, {'id': 'height-3-2', 'x': -415.3, 'z': -488.9}, {'id': 'height-4-0', 'x': -410.0, 'z': -506.0}, {'id': 'height-4-1', 'x': -409.3, 'z': -506.3}, {'id': 'height-4-2', 'x': -411.3, 'z': -504.9}, {'id': 'height-5-0', 'x': -502.0, 'z': -410.0}, {'id': 'height-5-1', 'x': -501.3, 'z': -410.3}, {'id': 'height-5-2', 'x': -503.3, 'z': -408.9}, {'id': 'height-6-0', 'x': -418.0, 'z': -490.0}, {'id': 'height-6-1', 'x': -417.3, 'z': -490.3}, {'id': 'height-6-2', 'x': -419.3, 'z': -488.9}, {'id': 'height-8-0', 'x': 498.0, 'z': 418.0}, {'id': 'height-8-1', 'x': 498.7, 'z': 417.7}, {'id': 'height-8-2', 'x': 496.7, 'z': 419.1}, {'id': 'height-9-0', 'x': 482.0, 'z': 422.0}, {'id': 'height-9-1', 'x': 482.7, 'z': 421.7}, {'id': 'height-9-2', 'x': 480.7, 'z': 423.1}, {'id': 'height-10-0', 'x': -422.0, 'z': -490.0}, {'id': 'height-10-1', 'x': -421.3, 'z': -490.3}, {'id': 'height-10-2', 'x': -423.3, 'z': -488.9}, {'id': 'height-11-0', 'x': 498.0, 'z': 422.0}, {'id': 'height-11-1', 'x': 498.7, 'z': 421.7}, {'id': 'height-11-2', 'x': 496.7, 'z': 423.1}, {'id': 'height-12-0', 'x': -510.0, 'z': -550.0}, {'id': 'height-12-1', 'x': -509.3, 'z': -550.3}, {'id': 'height-12-2', 'x': -511.3, 'z': -548.9}, {'id': 'height-boundary-0', 'x': -560.0, 'z': -560.0}, {'id': 'height-boundary-1', 'x': -530.0, 'z': -510.0}, {'id': 'height-boundary-2', 'x': 562.0, 'z': 562.0}, {'id': 'height-boundary-3', 'x': -2.0, 'z': -146.0}]
    for repetition in range(2):
        for spec in specs:
            row=dict(input=spec,repetition=repetition)
            try:
                create()
                row['height']=mapper.GetHeight(spec['x'],spec['z'])
                result['cases'].append(row)
            except Exception:
                row['error']=traceback.format_exc();result['errors'].append(row)
            finally:
                try:mapper.Terminate()
                except Exception:pass
    with open(os.path.join(game3d.get_doc_dir(),'phase7k0-b-height-v4.json'),'w') as stream:
        stream.write(json.dumps(result,default=repr))
    print('PHASE7K0B_HEIGHT_V4_DONE %s %s'%(len(result['cases']),len(result['errors'])))
_phase7k0b_shapes()
