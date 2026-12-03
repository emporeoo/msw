def _phase7k0b_wells_v12():
    import mapper, game3d, json, os, traceback
    buildings = __BUILDINGS__
    result = dict(version=12, run_env=mapper.RUN_ENV_SERVER, fps=30, repetitions=2,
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
    result['cases'] = []
    for repetition in range(2):
        for faction, x, z in __SPECS__:
            row = dict(input=[faction, x, z], repetition=repetition)
            try:
                create()
                guid = 900001 if faction == 1 else 900002
                row['add'] = add(guid, faction, x + 200. * (1 if faction == 1 else -1), z + 200. * (1 if faction == 1 else -1))
                row['height'] = mapper.GetHeight(x, z)
                row['is_obstacle'] = mapper.IsObstacle(x, z)
                row['is_obstacle2'] = mapper.IsObstacle2(guid, x, z)
                nearest = mapper.GetNearestPoint2(guid, x, z, 100.0)
                row['nearest'] = dict(nearest) if nearest else nearest
                if row['nearest']:
                    row['nearest_height'] = mapper.GetHeight(row['nearest']['x'], row['nearest']['z'])
                result['cases'].append(row)
            except Exception:
                row['error'] = traceback.format_exc(); result['errors'].append(row)
            finally:
                try: mapper.Terminate()
                except Exception: pass
    with open(os.path.join(game3d.get_doc_dir(), 'phase7k0-b-wells-v12.json'), 'w') as stream:
        stream.write(json.dumps(result, default=repr))
    print('PHASE7K0B_WELLS_V12_DONE %s %s' % (len(result['cases']), len(result['errors'])))
_phase7k0b_wells_v12()
