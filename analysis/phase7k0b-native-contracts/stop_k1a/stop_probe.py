def _phase7k1a_stop_diagnostic():
    import mapper, game3d, math3d, math, json, os, traceback
    buildings = __BUILDINGS__
    result = dict(version=1,run_env=mapper.RUN_ENV_SERVER,fps=30,repetitions=2,
        frozen_sha256='__FROZEN_SHA__',probe_source_sha256='__PROBE_SHA__',
        native_sha256='63a1f6e417cae3abb6ccf68f6d9489ce8f8a3f6d577d53b49253e7bd94914e9f',
        cases=[],errors=[])
    def create():
        returns=dict(create=mapper.Create('', '5v5_marvel', 0),buildings=[])
        if not returns['create']:raise ValueError('mapper create failed')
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
        returns['sub_tile']=mapper.CreateSubTile(3,0,0,0,0.,'5v5_marvel_inquanshui',0.)
        mapper.SetObstacleTableByTile(3,{(0,12):0,(1,13):0})
        for building in buildings:
            info=dict(building['mapper'])
            info['shape']=mapper.SHAPE_CIRCLE if info['shape']=='circle' else mapper.SHAPE_OBB
            returns['buildings'].append(dict(id=info['id'],value=mapper.AddBuilding(info)))
        return returns
    def add(x,z):
        ret=mapper.AddUnit(dict(id=900001,faction=1,x=x,z=z,radius=2.,model_radius=5.5,
            sight_day=135.,sight_night=135.,o=0.,speed=36.,priority=0,map_class=0,obstacle_class=10,
            flying=False,steering_speed=999.,walkable_angle=999.,enable_portal=True,tile_id=0))
        return dict(add=ret,no_obstacle=mapper.SetNoObstacle(900001,True))
    def add_target(gid,faction,x,z):
        value=mapper.AddUnit(dict(id=gid,faction=faction,x=x,z=z,radius=2.,model_radius=5.5,
            sight_day=135.,sight_night=135.,o=0.,speed=36.,priority=0,
            map_class=0 if faction==1 else 1,obstacle_class=10 if faction==1 else 11,
            flying=False,steering_speed=999.,walkable_angle=999.,enable_portal=True,tile_id=0))
        return dict(add=value,no_obstacle=mapper.SetNoObstacle(gid,True))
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
    def pool():
        return {str(f):[dict(v) for v in mapper.GetAllMovementInfo(f)] for f in [0,1,2]}
    specs = __FORCE_SPECS__
    for repetition in range(2):
        for spec in specs:
            row=dict(input=spec,repetition=repetition,returns={},queries=[],frames=[])
            try:
                row['setup_returns']=create();x,z=spec['start'];row['returns']['add_source']=add(x,z)
                row['returns']['targets']={}
                for gid,faction,tx,tz in spec['targets']:
                    row['returns']['targets'][str(gid)]=add_target(gid,faction,tx,tz)
                row['target_positions']={str(t[0]):dict(mapper.GetCurrentPositionInfo(t[0])) for t in spec['targets']}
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
                previous=vector(x,z);active=True;filtered=set()
                for frame in range(9):
                    update_return=mapper.Update(((frame+1)*1000//15)-(frame*1000//15))
                    position=mapper.GetCurrentPositionInfo(900001)
                    records={str(f):[dict(v) for v in mapper.GetAllMovementInfo(f)] for f in [0,1,2]}
                    mapper.CleanupMovementInfoPool()
                    snapshot=dict(frame=frame,position=dict(position),records=records,update_return=update_return,
                        terrain_height=mapper.GetHeight(position['x'],position['z']),crash=None)
                    own=records['1']
                    event_codes=[r['speed'] for r in own if r['id']==900001 and r['type']==mapper.MOVEMENT_TRANS]
                    if active and mapper.EVENT_UPDATE in event_codes:
                        current=vector(position['x'],position['z']);previous.y=current.y
                        direction=current-previous
                        if not direction.is_zero:
                            length=direction.length+15.;direction.normalize()
                            center=previous+direction*length*.5
                            heading=-math3d.vector_to_euler(direction).y
                            flags=15|mapper.AGGREGATE_DIST_SORT|mapper.AGGREGATE_FACTION_HOSTILE|mapper.AGGREGATE_RECTANGLE
                            raw=list(mapper.Aggregate(center.x,center.z,length*.5,10.,heading,900001,flags))
                            targets=[gid for gid in raw if gid in [t[0] for t in spec['targets'] if t[1]==2] and gid not in filtered]
                            filtered.update(targets)
                            check=dict(query=[center.x,center.z,length*.5,10.,heading],raw=raw,targets=targets)
                            snapshot['crash']=check;previous=current
                            if targets:
                                check['cached_position']=dict(x=current.x,y=current.y,z=current.z)
                                check['stop_return']=mapper.StopMove(900001);active=False
                                check['after_stop']=dict(mapper.GetCurrentPositionInfo(900001))
                                check['after_stop_records']=pool()
                                check['after_stop_records_reread']=pool()
                                check['obstacle']=mapper.IsObstacle2(900001,current.x,current.z)
                                check['nearest']=None;check['transport_return']=None;check['transport_called']=False
                                check['after_transport']=None;check['after_transport_records']=None
                                if check['obstacle']:
                                    nearest=mapper.GetNearestPoint2(900001,current.x,current.z,100.)
                                    check['nearest']=nearest
                                    if nearest:
                                        tx,tz=nearest['x'],nearest['z']
                                        check['nearest_obstacle']=mapper.IsObstacle(tx,tz)
                                        if check['nearest_obstacle']:
                                            again=mapper.GetNearestPoint2(900001,tx,tz,100.)
                                            check['nearest_again']=again
                                            if again:tx,tz=again['x'],again['z']
                                        check['transport_called']=True
                                        check['transport_return']=mapper.Transport(900001,tx,tz,0.,mapper.SMV_TELEPORT,False)
                                        check['after_transport']=dict(mapper.GetCurrentPositionInfo(900001))
                                        check['after_transport_records']=pool()
                                check['final_position']=dict(mapper.GetCurrentPositionInfo(900001))
                                check['post_records']={str(f):[dict(v) for v in mapper.GetAllMovementInfo(f)] for f in [0,1,2]}
                    if mapper.EVENT_END in event_codes:active=False
                    snapshot['active_after_callbacks']=active
                    row['frames'].append(snapshot)
                result['cases'].append(row)
            except Exception:
                row['error']=traceback.format_exc();result['errors'].append(row)
            finally:
                try:mapper.Terminate()
                except Exception:pass
    with open(os.path.join(game3d.get_doc_dir(),'phase7k0-k1a-stop-diagnostic.json'),'w') as stream:
        stream.write(json.dumps(result,default=repr))
    print('PHASE7K1A_STOP_DIAGNOSTIC_DONE %s %s'%(len(result['cases']),len(result['errors'])))
_phase7k1a_stop_diagnostic()
