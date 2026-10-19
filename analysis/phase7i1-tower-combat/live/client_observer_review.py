print('PHASE7I1_EPOCH __EPOCH__')


def _phase7i1_observe():
    # Read-only receiver observer for the 7H-2 hero death/respawn sequence. It wraps the
    # original NotifyManager.RecvNotifyMessage, logs entry and completion of the tracked
    # opcodes and samples the victim and main unit. It assigns no gameplay, auth or UI state.
    import json
    import gcore.bases.notify_manager as notify
    owner = notify.NotifyManager
    current = owner.RecvNotifyMessage
    if getattr(getattr(current, 'im_func', current), '_phase7i1_installed', False):
        return
    original = current
    tracked_ops = (85, 183, 84, 58, 252, 253, 258, 262, 461, 248, 251, 249, 247)
    victim_guid = 16
    tower_guid = 24  # review: sample the enemy tier-1 tower's client-side HP

    def simple(value):
        if hasattr(value, 'guid'):
            return dict(unit_guid=value.guid)
        if isinstance(value, (list, tuple)):
            return [simple(item) for item in value]
        if isinstance(value, dict):
            return dict((str(key), simple(item)) for key, item in value.items())
        if value is None or isinstance(value, (int, long, float, bool, basestring)):
            return value
        return '<unsupported>'

    def unit_state(unit):
        if unit is None:
            return None
        position = getattr(unit, 'position', None)
        return dict(guid=unit.guid, is_dead=getattr(unit, 'is_dead', None),
                    is_real_dead=getattr(unit, 'is_real_dead', None),
                    health=getattr(unit, 'health', None), max_health=getattr(unit, 'max_health', None),
                    reborn_line_time=getattr(unit, 'reborn_line_time', None),
                    kill_count=getattr(unit, 'kill_count', None),
                    death_count=getattr(unit, 'death_count', None),
                    x=getattr(position, 'x', None) if position is not None else None,
                    z=getattr(position, 'z', None) if position is not None else None)

    def receive(self, msg, notify_from=None):
        decoded = gencoder.decode(msg)
        opcode = decoded[-1]
        tracked = opcode in tracked_ops
        if tracked:
            print('PHASE7I1_RECV_ENTER ' + json.dumps(dict(opcode=opcode)))
        result = original(self, msg, notify_from)
        if tracked:
            try:
                main = visual_env.main_unit
                victim = visual_env.unit_system.unit_mgr.FindUnit(victim_guid, find_dead=True)
                main_state = unit_state(main)
                if main is not None:
                    main_state.update(gold=main.gold, total_gold=main.total_gold, exp=main.exp,
                                      level=main.lv)
                print('PHASE7I1_RECV_DONE ' + json.dumps(dict(opcode=opcode,
                    args=simple(decoded), tick=visual_env.total_tick_time,
                    server_tick=visual_env.sync_server_tick_time, main=main_state,
                    victim=unit_state(victim), tower=unit_state(
                        visual_env.unit_system.unit_mgr.FindUnit(tower_guid, find_dead=True))),
                    sort_keys=True))
            except Exception:
                print('PHASE7I1_OBSERVER_ERROR opcode=%s' % opcode)
        return result

    receive._phase7i1_installed = True
    owner.RecvNotifyMessage = receive
    print('PHASE7I1_RECEIVER_INSTALLED')
