print('PHASE7J2_EPOCH __EPOCH__')
def _phase7j2_observe():
    import json
    import __builtin__
    import gcore.bases.notify_manager as notify
    import gvisual.visuals.move_visual as movement
    current = notify.NotifyManager.RecvNotifyMessage
    if getattr(getattr(current, 'im_func', current), '_phase7j2_installed', False):
        return
    tracked = set()
    ids = (4124,4125,4041,4042,4122,4123,4039,4040,
           4120,4121,4037,4038,4126,4127,4043,4044)
    def serial(value):
        return getattr(value, 'guid', repr(value))
    def unit_state(guid):
        unit = visual_env.unit_system.unit_mgr.FindUnit(guid, find_dead=True)
        if unit is None:
            return None
        pos = unit.position
        model = getattr(unit, 'model', None)
        return dict(guid=unit.guid, x=pos.x, y=pos.y, z=pos.z,
            health=getattr(unit,'health',None), gold=getattr(unit,'gold',None),
            exp=getattr(unit,'exp',None), level=getattr(unit,'lv',None),
            moving=unit.is_ai_moving, animation=getattr(model,'cur_anim_name',None),
            anim_time=getattr(model,'anim_time',None), dead=unit.is_dead,
            model_present=model is not None, unit_id=getattr(unit,'unit_id',None),
            max_health=getattr(unit,'max_health',None), speed=getattr(unit,'speed',None))
    def sample():
        try:
            if tracked and visual_env is not None:
                print('PHASE7J2_SAMPLE ' + json.dumps(dict(tick=visual_env.total_tick_time,
                    units=[unit_state(g) for g in sorted(tracked)], hero=unit_state(11)),default=serial))
        except Exception as error:
            print('PHASE7J2_OBSERVER_ERROR ' + repr(error))
        finally:
            __builtin__.hall_env.timer_mgr.NewTimer(100,0,sample)
    original_movement = movement.MoveVisual.HandleAIMovement
    def handle(self, infos):
        print('PHASE7J2_HANDLE_ENTER ' + json.dumps(infos,default=serial))
        result = original_movement(self,infos)
        print('PHASE7J2_HANDLE_DONE ' + json.dumps(infos,default=serial))
        return result
    def receive(self,msg,notify_from=None):
        decoded = gencoder.decode(msg)
        opcode = decoded[-1]
        if opcode==245 and decoded[1] in ids:
            tracked.add(decoded[0])
        observe = opcode in (6,127,128,143,230,236,237,248,249,252,253,255,258,261,266,296,472,459,460,461,462,661,662,669,670) or (opcode==245 and decoded[1] in ids)
        observed = decoded
        if observe:
            print('PHASE7J2_RECV_ENTER ' + json.dumps(dict(tick=visual_env.total_tick_time,args=observed),default=serial))
        result = current(self,msg,notify_from)
        if observe:
            print('PHASE7J2_RECV_DONE ' + json.dumps(dict(tick=visual_env.total_tick_time,args=observed),default=serial))
        if opcode==249:
            tracked.discard(getattr(decoded[0],'guid',decoded[0]))
        return result
    receive._phase7j2_installed=True
    notify.NotifyManager.RecvNotifyMessage=receive
    handle._phase7j2_installed=True
    movement.MoveVisual.HandleAIMovement=handle
    __builtin__.hall_env.timer_mgr.NewTimer(100,0,sample)
    print('PHASE7J2_RECEIVER_INSTALLED')
