_phase7d1_control_installed = False


def _phase7d1_install_control():
    global _phase7d1_control_installed
    if _phase7d1_control_installed:
        return
    _phase7d1_control_installed = True
    import json, os, game3d, mapper, both.consts
    applied = [0]
    path = os.path.join(game3d.get_doc_dir(), 'phase7d1-control.json')
    ack = os.path.join(game3d.get_doc_dir(), 'phase7d1-control-ack.json')

    def poll():
        try:
            visual = __builtin__.__dict__.get('visual_env')
            unit = getattr(visual, 'main_unit', None)
            if (unit and getattr(visual, 'client_step', None) == both.consts.EClientStep.PLAYING
                    and os.path.exists(path)):
                with open(path) as stream:
                    command = json.load(stream)
                if command['sequence'] > applied[0]:
                    operation = command['operation']
                    if operation in ('remove', 'restore'):
                        if command['obstacle'] != 27:
                            raise ValueError('dev proof only permits building 27')
                        building = visual.unit_system.unit_mgr.building_dict[27]
                        if operation == 'remove':
                            mapper.RemoveBuilding(27)
                            building.set_invisible_flag(32, True)
                        else:
                            # Native Python 2 bindings accept byte-string keys, not JSON unicode keys.
                            info = dict((str(key), value) for key, value in command['mapper'].iteritems())
                            info['shape'] = mapper.SHAPE_CIRCLE
                            if not mapper.AddBuilding(info):
                                raise RuntimeError('native building restoration was rejected')
                            building.set_invisible_flag(32, False)
                        mapper.InitUnitTrace(unit.guid)
                        blocked = mapper.IsObstacle2(unit.guid,-384.4,-384.4)
                        if blocked != (operation == 'restore'):
                            raise RuntimeError('native obstacle state did not match the command')
                    applied[0] = command['sequence']
                    result = dict(sequence=applied[0], operation=operation,
                        unit_guid=unit.guid, total_tick=visual.total_tick_time,
                        native_position=mapper.GetCurrentPositionInfo(unit.guid),
                        obstacle_present=mapper.IsObstacle2(unit.guid,-384.4,-384.4),
                        development_only=True, damage_applied=False)
                    with open(ack, 'w') as stream:
                        json.dump(result, stream)
                    print('PHASE7D1_STATE ' + json.dumps(result))
        except Exception as error:
            print('PHASE7D1_CONTROL_ERROR ' + str(error))
        __builtin__.hall_env.timer_mgr.NewTimer(100, 0, poll)

    __builtin__.hall_env.timer_mgr.NewTimer(100, 0, poll)
