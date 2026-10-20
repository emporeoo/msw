print('PHASE7J0_EPOCH __EPOCH__')


def _phase7j0_observe():
    import json
    import __builtin__
    import gcore.bases.notify_manager as notify
    import gvisual.visuals.move_visual as movement
    current = notify.NotifyManager.RecvNotifyMessage
    if getattr(getattr(current, 'im_func', current), '_phase7j0_installed', False):
        return
    tracked = [None]

    def state():
        unit = visual_env.unit_system.unit_mgr.FindUnit(tracked[0], find_dead=True)
        if unit is None:
            return None
        pos = unit.position
        model = getattr(unit, 'model', None)
        return dict(guid=unit.guid, x=pos.x, y=pos.y, z=pos.z,
                    yaw=unit.orientation, moving=unit.is_ai_moving,
                    animation=getattr(model, 'cur_anim_name', None),
                    anim_time=getattr(model, 'anim_time', None),
                    dead=unit.is_dead)

    def sample():
        try:
            if tracked[0] is not None:
                print('PHASE7J0_SAMPLE ' + json.dumps(dict(
                    tick=visual_env.total_tick_time, unit=state())))
        except Exception as error:
            print('PHASE7J0_OBSERVER_ERROR ' + repr(error))
        finally:
            __builtin__.hall_env.timer_mgr.NewTimer(100, 0, sample)

    original_movement = movement.MoveVisual.HandleAIMovement

    def handle(self, infos):
        print('PHASE7J0_HANDLE_ENTER ' + json.dumps(infos))
        result = original_movement(self, infos)
        print('PHASE7J0_HANDLE_DONE ' + json.dumps(infos))
        return result

    def receive(self, msg, notify_from=None):
        decoded = gencoder.decode(msg)
        opcode = decoded[-1]
        if opcode == 245 and decoded[1] == 4039:
            tracked[0] = decoded[0]
        observe = opcode in (6, 143) or (opcode == 245 and decoded[1] == 4039)
        observed = list(decoded[:6]) + [245] if opcode == 245 else decoded
        if observe:
            print('PHASE7J0_RECV_ENTER ' + json.dumps(observed))
        result = current(self, msg, notify_from)
        if observe:
            print('PHASE7J0_RECV_DONE ' + json.dumps(observed))
        return result

    receive._phase7j0_installed = True
    notify.NotifyManager.RecvNotifyMessage = receive
    handle._phase7j0_installed = True
    if not getattr(getattr(original_movement, 'im_func', original_movement), '_phase7j0_installed', False):
        movement.MoveVisual.HandleAIMovement = handle
    __builtin__.hall_env.timer_mgr.NewTimer(100, 0, sample)
    print('PHASE7J0_RECEIVER_INSTALLED')
