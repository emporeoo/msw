def _phase7e1_observe():
    import json
    import mapper
    import gcore.bases.notify_manager as notify
    owner = notify.NotifyManager
    current = owner.RecvNotifyMessage
    if getattr(getattr(current, 'im_func', current), '_phase7e1_installed', False):
        return
    original = current
    cure_ids = set()

    def state(opcode):
        units = visual_env.unit_system.unit_mgr
        main = visual_env.main_unit
        records = []
        for guid in sorted(cure_ids | {37, 38}):
            unit = units.unit_dict.get(guid)
            records.append(dict(guid=guid, unit_id=unit.unit_id if unit else None,
                dead=unit.is_dead if unit else None, model=bool(unit and unit.model),
                mapper=mapper.GetCurrentPositionInfo(guid)))
        mask = []
        if main and visual_env.total_tick_time >= 7000:
            for z in range(-117, -44, 4):
                for x in range(-147, -74, 4):
                    mask.append(bool(mapper.IsObstacle2(main.guid, float(x), float(z))))
        print('PHASE7E1_JSON ' + json.dumps(dict(opcode=opcode,
            tick=visual_env.total_tick_time, faction=visual_env.this_faction,
            units=records, mask=mask, cure_count=sum(u.unit_id == 4999 for u in units.unit_dict.values())),
            sort_keys=True))

    def receive(self, msg, notify_from=None):
        decoded = gencoder.decode(msg)
        opcode = decoded[-1]
        result = original(self, msg, notify_from)
        try:
            if opcode == 245 and decoded[1] == 4999:
                cure_ids.add(decoded[0])
            if opcode in (350, 351, 248, 249, 362) or (opcode == 245 and decoded[1] == 4999):
                state(opcode)
        except Exception as error:
            print('PHASE7E1_OBSERVER_ERROR ' + repr(error))
        return result

    receive._phase7e1_installed = True
    owner.RecvNotifyMessage = receive
    print('PHASE7E1_OBSERVER_INSTALLED')
