_combat_originals = {}


def _combat_observe(gate):
    import json
    from mbengine.client.AsioUdpGateClient import AsioUdpGateClient
    from mbengine.client.ServerProxy import AsioServerProxy

    def record(event, **values):
        values.update(event=event, tick=gtime.Tick())
        print('PHASE7B_JSON ' + json.dumps(values, sort_keys=True))

    key = (AsioUdpGateClient, 'connect_reply')
    original_reply = _combat_originals.setdefault(key, AsioUdpGateClient.connect_reply)

    def reply(self, typ, entityid, extramsg):
        record('connect_reply_enter', is_combat=self.is_combat, typ=typ,
            compressed=self.compressor, encrypted=self.encrypted, received_seq=self.received_seq)
        result = original_reply(self, typ, entityid, extramsg)
        record('connect_reply_completed', is_combat=self.is_combat, con_type=self.con_type,
            compressed=self.compressor, encrypted=self.encrypted, received_seq=self.received_seq)
        return result

    AsioUdpGateClient.connect_reply = reply
    key = (AsioServerProxy, 'call_service_method')
    original_service = _combat_originals.setdefault(key, AsioServerProxy.call_service_method)

    def service(self, service_type, methodname, parameters=None, service_subid=-1, hash_key=0, entityid=None):
        if self.stub.is_combat:
            record('combat_service_call', service=service_type, method=methodname,
                service_subid=service_subid, entityid=str(entityid or self.getownerid()),
                parameter_keys=sorted(parameters or {}))
        result = original_service(self, service_type, methodname, parameters, service_subid, hash_key, entityid)
        if self.stub.is_combat:
            record('combat_service_call_completed', method=methodname)
        return result

    AsioServerProxy.call_service_method = service
    import gcore.bases.notify_manager as notify
    key = (notify.NotifyManager, 'RecvNotifyMessage')
    original_notify = _combat_originals.setdefault(key, notify.NotifyManager.RecvNotifyMessage)

    def recv_notify(self, msg, notify_from=None):
        decoded = gencoder.decode(msg)
        record('bootstrap_notify_enter', opcode=decoded[-1], argument_count=len(decoded) - 1)
        result = original_notify(self, msg, notify_from)
        record('bootstrap_notify_completed', opcode=decoded[-1], client_step=visual_env.client_step)
        if decoded[-1] == 228:
            record('start_game_go_received', client_step=visual_env.client_step)
        if decoded[-1] in (591, 556) or (decoded[-1] == 245 and decoded[0] >= 63):
            try:
                ui = gui.combat_ui
                heads = None
                for owner in (ui, getattr(ui, 'minimap_ui', None)):
                    ctrl = getattr(getattr(owner, 'minimap_ctrl', None), 'head_boss_ctrl', None)
                    if ctrl is not None:
                        heads = sorted(getattr(ctrl, 'event_dict', {}))
                        break
                units = visual_env.unit_system.unit_mgr
                record('pregame_notify_state', opcode=decoded[-1], arguments=decoded[:4] if decoded[-1] != 245 else decoded[:3],
                    client_step=visual_env.client_step, game_status=visual_env.combat_game.status,
                    combat_ui=bool(ui), boss_head_events=heads,
                    big_boss_spawn_time=getattr(ui, 'big_boss_spawn_time', None),
                    small_boss_spawn_time=getattr(ui, 'small_boss_spawn_time', None),
                    ori_boss_spawn_time=getattr(ui, 'ori_boss_spawn_time', None),
                    unit_count=len(units.unit_dict), building_count=len(units.building_dict),
                    hero_count=len(units.hero_dict),
                    helper_units=[dict(guid=u.guid, unit_id=u.unit_id, faction=u.faction, sub_type=u.sub_type,
                        health=u.health, x=u.position.x, z=u.position.z, model=bool(u.model))
                        for u in sorted(units.unit_dict.values(), key=lambda u: u.guid) if u.guid >= 63],
                    map_component_iteration=list(visual_env.map_visual.play_comps),
                    total_tick=visual_env.total_tick_time, sync_server_tick=visual_env.sync_server_tick_time)
            except Exception as error:
                record('observer_error', opcode=decoded[-1], error=repr(error))
        if decoded[-1] in (235, 222, 245, 246, 350, 409):
            actors = visual_env.actor_system.actor_dict
            units = visual_env.unit_system.unit_mgr.unit_dict
            record('startup_notify_state', opcode=decoded[-1], total_tick=visual_env.total_tick_time,
                sync_server_tick=visual_env.sync_server_tick_time, multi_tick_times=visual_env.multi_tick_times,
                main_unit_guid=visual_env.main_unit.guid if visual_env.main_unit else None,
                map_components=sorted(visual_env.map_visual.play_comps),
                unit_count=len(units),
                actors=[dict(guid=a.guid, player_guid=a.player_guid, faction=a.faction,
                    hero=a.select_hero_id, computer=a.is_computer, main_unit_guid=a.main_unit_guid)
                    for a in sorted(actors.values(), key=lambda a: a.guid)])
            if decoded[-1] == 409:
                record('map_init_runtime', client_step=visual_env.client_step,
                    game_status=visual_env.combat_game.status,
                    grass_count=len(visual_env.grass_visual.grass_visual_dict),
                    components={name: type(comp).__module__ for name, comp in visual_env.map_visual.play_comps.items()},
                    units=[dict(guid=u.guid, unit_id=u.unit_id, faction=u.faction,
                        actor_guid=u.actor.guid if u.actor else None, health=u.health,
                        x=u.position.x, z=u.position.z, yaw=u.orientation,
                        model=bool(u.model), lv=u.lv)
                        for u in sorted(units.values(), key=lambda u: u.guid)])
        return result

    notify.NotifyManager.RecvNotifyMessage = recv_notify

    key = (gui, 'UpdateLoadingPercent')
    original_percent = _combat_originals.setdefault(key, gui.UpdateLoadingPercent)

    def update_percent(percent, player_guid=None, is_play=False):
        result = original_percent(percent, player_guid, is_play=is_play)
        record('loading_ui_updated', progress=percent, player_guid=player_guid)
        return result

    gui.UpdateLoadingPercent = update_percent

    def sample():
        visual = __builtin__.__dict__.get('visual_env')
        game = getattr(visual, 'combat_game', None)
        selection = getattr(visual, 'hero_select_visual', None)
        panel = gui.select_ui.GetHeroSelectPanel() if gui.select_ui else None
        record('bootstrap_sample', client_step=getattr(visual, 'client_step', None),
            stage=genv.stage_state, status=genv.player.statusGet() if genv.player else None,
            visual_sync=getattr(visual, 'IS_SYNC', None), map_name=getattr(visual, 'map_name', None),
            map_guid=getattr(visual, 'map_guid', None), match_id=getattr(visual, 'match_id', None),
            game_status=getattr(game, 'status', None),
            members=sorted(game.combat_member_dict) if game else None,
            ai_members=sorted(game.ai_combat_member_dict) if game else None,
            roster=[dict(guid=m.player_guid, type=m.type, pos=m.position, faction=m.faction,
                hero=m.select_hero_id, status=m.select_status, load_progress=m.load_progress)
                for m in game.member_position_dict.values()] if game else None,
            select_period=getattr(selection, 'select_period', None),
            active_players=getattr(selection, 'active_player_list', None),
            period_end_tick=getattr(selection, 'period_end_tick', None),
            visual_tick=getattr(visual, 'total_tick_time', None),
            ui_selected_hero=getattr(getattr(panel, 'panel_team', None), 'selected_hero_id', None),
            ui_display_hero=getattr(panel, 'display_hero_id', None),
            ui_has_selected=getattr(panel, 'has_selected_hero', None),
            available_count=len(selection.own_hero_dict) if selection else None,
            select_ui=bool(gui.select_ui), combat_ui=bool(gui.combat_ui))
        load = getattr(visual, 'load_visual', None)
        if visual and getattr(visual, 'client_step', None) == both.consts.EClientStep.PLAYING:
            unit = getattr(visual, 'main_unit', None)
            if unit:
                record('gameplay_sample', client_step=visual.client_step, game_status=game.status,
                    total_tick=visual.total_tick_time, sync_server_tick=visual.sync_server_tick_time,
                    frame_index=visual.frame_index, main_unit_guid=unit.guid,
                    x=unit.position.x, z=unit.position.z, speed=unit.speed, orientation=unit.orientation,
                    move_rocker_o=unit.move_rocker_o, input_last_rocker_o=unit.input_last_rocker_o,
                    last_back_pong=visual.last_back_pong, last_send_ping=visual.last_send_ping,
                    snapshot_count=len(unit.snapshot), receive_new_packet=unit.receive_new_packet,
                    force_ai=unit.force_ai, combat_fx_playing=gui.combat_fx_playing,
                    human_units=[dict(guid=u.guid, actor_guid=u.actor.guid,
                        x=u.position.x, z=u.position.z, speed=u.speed,
                        orientation=u.orientation, snapshot_count=len(u.snapshot),
                        model=bool(u.model)) for u in visual.unit_system.unit_mgr.hero_dict.values()
                        if u.actor and not u.actor.is_computer])
        if load and getattr(visual, 'client_step', None) in (both.consts.EClientStep.LOADING, both.consts.EClientStep.WAITING):
            record('loading_sample', client_step=visual.client_step,
                game_status=getattr(game, 'status', None),
                progress=getattr(load, 'loading_progress', None),
                step=type(load.load_step).__name__ if load.load_step else None,
                is_loaded=getattr(load, 'is_loaded', None),
                has_send_finish=getattr(load, 'has_send_finish', None))
        __builtin__.hall_env.timer_mgr.NewTimer(1000, 0, sample)

    __builtin__.hall_env.timer_mgr.NewTimer(1000, 0, sample)
    record('combat_observer_installed')
