def _phase7k0b_force():
    import mapper, game3d, math3d, math, json, os, traceback
    buildings = __BUILDINGS__
    result = dict(version=7,run_env=mapper.RUN_ENV_SERVER,fps=30,repetitions=2,
        native_sha256='63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f',
        cases=[],errors=[])
    def create():
        if not mapper.Create('', '5v5_marvel', 0):raise ValueError('mapper create failed')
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
    def add(x,z):
        ret=mapper.AddUnit(dict(id=900001,faction=1,x=x,z=z,radius=2.,model_radius=5.5,
            sight_day=135.,sight_night=135.,o=0.,speed=36.,priority=0,map_class=0,obstacle_class=10,
            flying=False,steering_speed=999.,walkable_angle=999.,enable_portal=True,tile_id=0))
        mapper.SetNoObstacle(900001,True)
        return ret
    def vector(x,z):return math3d.vector(x,mapper.GetHeight(x,z),z)
    def ray(start,end,queries):
        delta=end-start;delta.y=0
        if delta.is_zero:return end
        length=delta.length;delta.normalize()
        angle=math.atan2(delta.z,delta.x)
        hit=mapper.RayCast(start.x,start.z,angle,900001)
        queries.append(dict(kind='ray',start=[start.x,start.z],end=[end.x,end.z],heading=angle,hit=hit))
        distance=math.sqrt((hit['x']-start.x)**2+(hit['z']-start.z)**2)
        if distance<length:return math3d.vector(hit['x'],end.y,hit['z'])
        return end
    def obstacle_hit(start,end,queries):
        delta=end-start;delta.y=0;length=delta.length
        if length<.5:return None
        delta.normalize();angle=math.atan2(delta.z,delta.x)
        hit=mapper.RayCast(start.x,start.z,angle,900001)
        is_hit=(hit['x']-start.x)**2+(hit['z']-start.z)**2<length**2-.5
        queries.append(dict(kind='get_hit_obstacle',start=[start.x,start.z],end=[end.x,end.z],heading=angle,hit=hit,is_hit=is_hit))
        return math3d.vector(hit['x'],0,hit['z']) if is_hit else None
    specs = [{'distance': 16.0, 'heading': 0.29, 'id': 'forecast-00', 'kind': 'force', 'source_spell': 100121, 'speed_rate': 0.5, 'start': [-448.0, -452.0], 'target_pos_offset': 150.0, 'time_ms': 400, 'yard_to_meter': 0.1}, {'distance': 36.0, 'heading': 0.29, 'id': 'forecast-01', 'kind': 'force', 'source_spell': 100121, 'speed_rate': 0.5, 'start': [-448.0, -452.0], 'target_pos_offset': 150.0, 'time_ms': 400, 'yard_to_meter': 0.1}, {'distance': 64.0, 'heading': 0.29, 'id': 'forecast-02', 'kind': 'force', 'source_spell': 100121, 'speed_rate': 0.5, 'start': [-448.0, -452.0], 'target_pos_offset': 150.0, 'time_ms': 400, 'yard_to_meter': 0.1}, {'distance': 16.0, 'heading': 0.61, 'id': 'forecast-03', 'kind': 'force', 'source_spell': 100121, 'speed_rate': 0.5, 'start': [-448.0, -452.0], 'target_pos_offset': 150.0, 'time_ms': 400, 'yard_to_meter': 0.1}, {'distance': 36.0, 'heading': -0.71, 'id': 'forecast-04', 'kind': 'force', 'source_spell': 100121, 'speed_rate': 0.5, 'start': [-438.0, -478.0], 'target_pos_offset': 150.0, 'time_ms': 400, 'yard_to_meter': 0.1}, {'distance': 64.0, 'heading': -0.71, 'id': 'forecast-05', 'kind': 'force', 'source_spell': 100121, 'speed_rate': 0.5, 'start': [-438.0, -478.0], 'target_pos_offset': 150.0, 'time_ms': 400, 'yard_to_meter': 0.1}, {'distance': 36.0, 'heading': -1.5707963267948966, 'id': 'forecast-06', 'kind': 'force', 'source_spell': 100121, 'speed_rate': 0.5, 'start': [-438.0, -478.0], 'target_pos_offset': 150.0, 'time_ms': 400, 'yard_to_meter': 0.1}, {'distance': 64.0, 'heading': -1.5707963267948966, 'id': 'forecast-07', 'kind': 'force', 'source_spell': 100121, 'speed_rate': 0.5, 'start': [-438.0, -478.0], 'target_pos_offset': 150.0, 'time_ms': 400, 'yard_to_meter': 0.1}, {'distance': 36.0, 'heading': 3.141592653589793, 'id': 'forecast-08', 'kind': 'force', 'source_spell': 100121, 'speed_rate': 0.5, 'start': [-478.0, -438.0], 'target_pos_offset': 150.0, 'time_ms': 400, 'yard_to_meter': 0.1}, {'distance': 64.0, 'heading': 3.141592653589793, 'id': 'forecast-09', 'kind': 'force', 'source_spell': 100121, 'speed_rate': 0.5, 'start': [-478.0, -438.0], 'target_pos_offset': 150.0, 'time_ms': 400, 'yard_to_meter': 0.1}, {'id': 'forecast-10', 'kind': 'force', 'start': [-446.0, -426.0], 'heading': 3.141592653589793, 'distance': 36.0, 'source_spell': 100121, 'target_pos_offset': 150.0, 'yard_to_meter': 0.1, 'time_ms': 400, 'speed_rate': 0.5}, {'id': 'forecast-11', 'kind': 'force', 'start': [-446.0, -422.0], 'heading': 3.141592653589793, 'distance': 36.0, 'source_spell': 100121, 'target_pos_offset': 150.0, 'yard_to_meter': 0.1, 'time_ms': 400, 'speed_rate': 0.5}, {'id': 'forecast-12', 'kind': 'force', 'start': [-446.0, -418.0], 'heading': 3.141592653589793, 'distance': 36.0, 'source_spell': 100121, 'target_pos_offset': 150.0, 'yard_to_meter': 0.1, 'time_ms': 400, 'speed_rate': 0.5}, {'id': 'forecast-13', 'kind': 'force', 'start': [-446.0, -414.0], 'heading': 3.141592653589793, 'distance': 36.0, 'source_spell': 100121, 'target_pos_offset': 150.0, 'yard_to_meter': 0.1, 'time_ms': 400, 'speed_rate': 0.5}, {'id': 'forecast-14', 'kind': 'force', 'start': [-446.0, -410.0], 'heading': -1.5707963267948966, 'distance': 36.0, 'source_spell': 100121, 'target_pos_offset': 150.0, 'yard_to_meter': 0.1, 'time_ms': 400, 'speed_rate': 0.5}, {'id': 'forecast-15', 'kind': 'force', 'start': [-446.0, -406.0], 'heading': -1.5707963267948966, 'distance': 36.0, 'source_spell': 100121, 'target_pos_offset': 150.0, 'yard_to_meter': 0.1, 'time_ms': 400, 'speed_rate': 0.5}]
    for repetition in range(2):
        for spec in specs:
            row=dict(input=spec,repetition=repetition,returns={},queries=[],frames=[])
            try:
                create();x,z=spec['start'];row['returns']['add_source']=add(x,z)
                row['start_obstacle']=mapper.IsObstacle2(900001,x,z)
                row['initial_position']=dict(mapper.GetCurrentPositionInfo(900001))
                start=vector(x,z);angle=spec['heading'];distance=spec['distance']
                target=vector(x+math.cos(angle)*distance,z+math.sin(angle)*distance)
                row['requested_destination']=[target.x,target.y,target.z]
                if spec['kind']=='force':
                    pos=ray(start,target,row['queries'])
                    if (pos-start).length_sqr >= (target-start).length_sqr*.49:
                        row['branch']='ray-at-least-70-percent';target=pos
                    else:
                        direction=target-start;direction.y=0
                        if direction.is_zero:
                            row['branch']='zero-direction';target=pos
                        else:
                            direction.normalize();offset_dir=math3d.vector(-direction.z,0,direction.x)
                            offset=spec['target_pos_offset']*spec['yard_to_meter']
                            side=target+offset_dir*offset
                            if obstacle_hit(start+offset_dir*offset,side,row['queries']):
                                side=target-offset_dir*offset
                                if obstacle_hit(start-offset_dir*offset,side,row['queries']):
                                    obstacle_hit(start,side,row['queries'])
                                    row['branch']='both-sides-blocked';target=pos
                                else:
                                    row['branch']='negative-side'
                            else:row['branch']='positive-side'
                            if row['branch']!='both-sides-blocked':
                                row['target_obstacle']=mapper.IsObstacle2(900001,target.x,target.z)
                                if row['target_obstacle']:target=side
                                else:row['branch']+='-target-clear'
                row['resolved_destination']=[target.x,target.y,target.z]
                distance=math.sqrt((target.x-start.x)**2+(target.z-start.z)**2)
                duration=spec['time_ms']/1000.
                start_speed=2*(distance/duration)/(spec['speed_rate']+1)
                acceleration=(start_speed*spec['speed_rate']-start_speed)/duration
                delta_height=target.y-start.y
                if delta_height > 0:
                    height_acc=-2*delta_height/(duration*duration)
                    height_speed=2*delta_height/duration
                else:
                    height_acc=2*delta_height/(duration*duration)
                    height_speed=0.
                expr_x='(%s) * t + (%s) * t * t / 2'%(start_speed,acceleration)
                expr_z='%s + (%s) * t + (%s) * t * t'%(0,height_speed,height_acc*.5-1./10000.)
                orientation=math.atan2(target.z-start.z,target.x-start.x)
                row['expression']=dict(duration=duration,x=expr_x,y='0',z=expr_z,
                    start_speed=start_speed,acceleration=acceleration,height_acc=height_acc,height_speed=height_speed,
                    orientation=orientation,type=mapper.SMV_TERRAIN,reset_height=True)
                row['returns']['translate']=mapper.TranslateByExpression(900001,duration,orientation,expr_x,'0',expr_z,mapper.SMV_TERRAIN,True)
                for frame in range(18):
                    mapper.Update(((frame+1)*1000//30)-(frame*1000//30))
                    position=mapper.GetCurrentPositionInfo(900001)
                    records={str(f):[dict(v) for v in mapper.GetAllMovementInfo(f)] for f in [0,1,2]}
                    mapper.CleanupMovementInfoPool()
                    row['frames'].append(dict(frame=frame,position=dict(position) if position else None,records=records,terrain_height=mapper.GetHeight(position['x'],position['z'])))
                result['cases'].append(row)
            except Exception:
                row['error']=traceback.format_exc();result['errors'].append(row)
            finally:
                try:mapper.Terminate()
                except Exception:pass
    with open(os.path.join(game3d.get_doc_dir(),'phase7k0-b-force-v7.json'),'w') as stream:
        stream.write(json.dumps(result,default=repr))
    print('PHASE7K0B_FORCE_V7_DONE %s %s'%(len(result['cases']),len(result['errors'])))
_phase7k0b_force()
