print('PHASEEQ1_EPOCH __EPOCH__')


def _phase_eq1_observe():
    # Observe original receiver completion without assigning gameplay, auth or UI state.
    # v2 (7I-2 correction): also tracks 661/662 and samples buff_info_dict (read-only).
    import json
    import gcore.bases.notify_manager as notify
    owner = notify.NotifyManager
    current = owner.RecvNotifyMessage
    if getattr(getattr(current, 'im_func', current), '_phase_eq1_installed', False):
        return
    original = current
    tracked_ops = (265, 261, 255, 230, 252, 245)
    victim_guid = 16
    tower_guid = 24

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
                    immune=simple(getattr(unit, 'immune_info_dict', {})),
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
            print('PHASEEQ1_RECV_ENTER ' + json.dumps(dict(opcode=opcode,args=simple(decoded))))
        result = original(self, msg, notify_from)
        if tracked:
            try:
                main = visual_env.main_unit
                victim = visual_env.unit_system.unit_mgr.FindUnit(victim_guid, find_dead=True)
                main_state = unit_state(main)
                if main is not None:
                    main_state.update(equipments=list(main.equipments), attack=main.atk_damage, armor=main.phy_armor, gold=main.gold, total_gold=main.total_gold, exp=main.exp,
                                      level=main.lv)
                print('PHASEEQ1_RECV_DONE ' + json.dumps(dict(opcode=opcode,
                    args=simple(decoded), tick=visual_env.total_tick_time,
                    server_tick=visual_env.sync_server_tick_time, main=main_state,
                    victim=unit_state(victim), tower=unit_state(
                        visual_env.unit_system.unit_mgr.FindUnit(tower_guid, find_dead=True))),
                    sort_keys=True))
                print('PHASEEQ1_STRUCTURES ' + json.dumps(dict((str(g), unit_state(visual_env.unit_system.unit_mgr.FindUnit(g, find_dead=True))) for g in (24,25,26,34,41,42,12))))
                # 7I-2 correction: original visual-buff registry (buff_guid -> buff_id) and immunity.
                buffs = {}
                for g in (21, 22, 25, 26, 27, 34, 45, 46, 49, 50):
                    unit = visual_env.unit_system.unit_mgr.FindUnit(g, find_dead=True)
                    if unit is not None:
                        buffs[str(g)] = dict(buff_info=dict((str(k), getattr(v, 'buff_id', None))
                            for k, v in getattr(unit, 'buff_info_dict', {}).items()),
                            immune_tmpl=simple(getattr(unit, 'immune_tmpl_dict', {})))
                print('PHASEEQ1_BUFFS ' + json.dumps(dict(opcode=opcode, buffs=buffs), sort_keys=True))
            except Exception:
                print('PHASEEQ1_OBSERVER_ERROR opcode=%s' % opcode)
        return result

    receive._phase_eq1_installed = True
    owner.RecvNotifyMessage = receive
    print('PHASEEQ1_RECEIVER_INSTALLED')
