print('PHASE7J1_EPOCH __EPOCH__')
def _phase7j1_observe():
    import json
    import __builtin__
    import gcore.bases.notify_manager as notify
    import gvisual.visuals.move_visual as movement
    current = notify.NotifyManager.RecvNotifyMessage
    if getattr(getattr(current, 'im_func', current), '_phase7j1_installed', False):
        return
    tracked = set()
    ids = (4124,4125,4041,4042,4122,4123,4039,4040)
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
            model_present=model is not None)
    def sample():
        try:
            if tracked:
                print('PHASE7J1_SAMPLE ' + json.dumps(dict(tick=visual_env.total_tick_time,
                    units=[unit_state(g) for g in sorted(tracked)], hero=unit_state(11)),default=serial))
        except Exception as error:
            print('PHASE7J1_OBSERVER_ERROR ' + repr(error))
        finally:
            __builtin__.hall_env.timer_mgr.NewTimer(100,0,sample)
    original_movement = movement.MoveVisual.HandleAIMovement
    def handle(self, infos):
        print('PHASE7J1_HANDLE_ENTER ' + json.dumps(infos,default=serial))
        result = original_movement(self,infos)
        print('PHASE7J1_HANDLE_DONE ' + json.dumps(infos,default=serial))
        return result
    def receive(self,msg,notify_from=None):
        decoded = gencoder.decode(msg)
        opcode = decoded[-1]
        if opcode==245 and decoded[1] in ids:
            tracked.add(decoded[0])
        observe = opcode in (6,127,128,143,248,249,252,253,255,258,296,472) or (opcode==245 and decoded[1] in ids)
        observed = list(decoded[:7])+[245] if opcode==245 else decoded
        if observe:
            print('PHASE7J1_RECV_ENTER ' + json.dumps(dict(tick=visual_env.total_tick_time,args=observed),default=serial))
        result = current(self,msg,notify_from)
        if observe:
            print('PHASE7J1_RECV_DONE ' + json.dumps(dict(tick=visual_env.total_tick_time,args=observed),default=serial))
        return result
    receive._phase7j1_installed=True
    notify.NotifyManager.RecvNotifyMessage=receive
    handle._phase7j1_installed=True
    movement.MoveVisual.HandleAIMovement=handle
    __builtin__.hall_env.timer_mgr.NewTimer(100,0,sample)
    print('PHASE7J1_RECEIVER_INSTALLED')
