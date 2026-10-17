def _phase7f1_observe():
    import json
    import mapper
    import gcore.bases.notify_manager as notify
    owner = notify.NotifyManager
    current = owner.RecvNotifyMessage
    if getattr(getattr(current, 'im_func', current), '_phase7f1_installed', False):
        return
    original = current
    targets = set()

    def state(opcode, decoded):
        units = visual_env.unit_system.unit_mgr
        main = visual_env.main_unit
        rows = []
        for guid in sorted(targets):
            unit = units.unit_dict.get(guid)
            rows.append(dict(guid=guid, unit_id=unit.unit_id if unit else None,
                health=unit.health if unit else None, max_health=unit.max_health if unit else None,
                dead=unit.is_dead if unit else None, model=bool(unit and unit.model),
                mapper=mapper.GetCurrentPositionInfo(guid)))
        mask = []
        if main and visual_env.total_tick_time >= 7000:
            for z in range(-117, -44, 4):
                for x in range(-147, -74, 4):
                    mask.append(bool(mapper.IsObstacle2(main.guid, float(x), float(z))))
        print('PHASE7F1_JSON ' + json.dumps(dict(opcode=opcode,
            tick=visual_env.total_tick_time, targets=rows,
            main=dict(guid=main.guid, health=main.health, gold=main.gold,
                total_gold=main.total_gold, exp=main.exp, total_exp=main.total_exp,
                x=main.position.x, z=main.position.z) if main else None,
            cure_count=sum(u.unit_id == 4999 for u in units.unit_dict.values()), mask=mask), sort_keys=True))

    def receive(self, msg, notify_from=None):
        decoded = gencoder.decode(msg)
        opcode = decoded[-1]
        result = original(self, msg, notify_from)
        try:
            if opcode == 245 and decoded[1] == 4039:
                targets.add(decoded[0])
            if opcode in (252, 253, 258, 248, 249) or (targets and opcode == 235) or (opcode == 245 and decoded[1] == 4039):
                state(opcode, decoded)
        except Exception as error:
            print('PHASE7F1_OBSERVER_ERROR ' + repr(error))
        return result

    receive._phase7f1_installed = True
    owner.RecvNotifyMessage = receive
    print('PHASE7F1_OBSERVER_INSTALLED')
