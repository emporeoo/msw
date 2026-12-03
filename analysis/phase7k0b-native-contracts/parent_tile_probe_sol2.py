def _phase7k0b_parent_tile_sol2():
    import mapper, game3d, json, os, traceback
    result = dict(version='parent-tile-sol2-v1', run_env=mapper.RUN_ENV_SERVER,
                  native_sha256='63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f',
                  cases=[], errors=[])
    for repetition in range(2):
        for spec in __SPECS__:
            row = dict(input=spec, repetition=repetition, returns={})
            result['cases'].append(row)
            try:
                ret = row['returns']
                ret['create'] = mapper.Create('', '5v5_marvel', 0)
                if not ret['create']:
                    raise ValueError('mapper create failed')
                mapper.SetFPS(30)
                mapper.SetUseWorldCoor(False)
                mapper.SetRunEnv(mapper.RUN_ENV_SERVER)
                mapper.SetMessageMode(mapper.MESSAGE_REMOTE)
                mapper.SetObstacleTable({(0,12):0,(1,13):0})
                guid, faction, x, z = spec
                row['missing_tile'] = mapper.GetParentTileId(guid)
                info = dict(id=guid, faction=faction, x=x, z=z, radius=2., model_radius=5.5,
                    sight_day=135., sight_night=135., o=0., speed=36., priority=0,
                    map_class=0 if faction==1 else 1, obstacle_class=10 if faction==1 else 11,
                    flying=False, steering_speed=999., walkable_angle=999., enable_portal=True, tile_id=0)
                ret['add'] = mapper.AddUnit(info)
                mapper.SetNoObstacle(guid, True)
                row['root_tile'] = mapper.GetParentTileId(guid)
                position = mapper.GetCurrentPositionInfo(guid)
                row['registered_position'] = dict(position) if position else position
                ret['same_root'] = mapper.SetParentTile(guid, 0, x, z, 0.)
                ret['create_subtile'] = mapper.CreateSubTile(2,0,0,0,0.,'5v5_marvel_wuzhudang',0.)
                mapper.SetObstacleTableByTile(2,{(0,12):0,(1,13):0})
                ret['to_subtile'] = mapper.SetParentTile(guid, 2, x, z, 0.)
                row['subtile'] = mapper.GetParentTileId(guid)
                ret['same_subtile'] = mapper.SetParentTile(guid, 2, x, z, 0.)
                ret['to_root'] = mapper.SetParentTile(guid, 0, x, z, 0.)
                row['restored_tile'] = mapper.GetParentTileId(guid)
                ret['remove'] = mapper.RemoveUnit(guid)
                row['removed_tile'] = mapper.GetParentTileId(guid)
                ret['set_removed'] = mapper.SetParentTile(guid, 0, x, z, 0.)
            except Exception:
                row['error'] = traceback.format_exc()
                result['errors'].append(row['error'])
            finally:
                try:
                    mapper.Terminate()
                except Exception:
                    pass
    with open(os.path.join(game3d.get_doc_dir(), 'phase7k0-b-parent-tile-sol2-v1.json'), 'w') as stream:
        stream.write(json.dumps(result, default=repr))
    print('PHASE7K0B_PARENT_TILE_SOL2_DONE %s %s' % (len(result['cases']), len(result['errors'])))
_phase7k0b_parent_tile_sol2()
