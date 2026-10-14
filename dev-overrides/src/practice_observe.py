_practice_originals = {}


def _practice_observe(gate):
    import json
    import gvisual.visual_main as visual_main
    import game_hall.hall_main as hall
    import gcore.bases.notify_manager as notify
    import ui.panel_mgr
    from mbengine.common.RpcIndex import RpcIndexer

    def clean(value):
        if value is None or isinstance(value, (bool, int, long, float, basestring)):
            return value
        if isinstance(value, dict):
            return {str(k): clean(v) for k, v in value.iteritems()}
        if isinstance(value, (tuple, list)):
            return [clean(v) for v in value]
        return str(value)

    def record(event, **values):
        values.update(event=event, tick=gtime.Tick())
        print('PHASE6C_JSON ' + json.dumps(clean(values), sort_keys=True))

    def sample():
        try:
            player = genv.player
            visual = __builtin__.__dict__.get('visual_env')
            core = __builtin__.__dict__.get('core_env')
            game = getattr(core, 'combat_game', None)
            unit = getattr(visual, 'main_unit', None)
            current = gui.current_uistage
            values = dict(stage=genv.stage_state, current_ui=current.__class__.__name__ if current else None,
                player_guid=player.guid if player else None, aid=player.aid if player else None,
                status=player.statusGet() if player else None, gate_status=gate.status,
                panels=sorted(ui.panel_mgr.PANEL_DICT), visual_present=bool(visual), core_present=bool(core))
            if visual:
                values.update(map_name=visual.map_name, match_id=visual.match_id, visual_sync=visual.IS_SYNC,
                    player_guid_in_visual=visual.player_guid, visual_tick=visual.total_tick_time,
                    faction=visual.this_faction)
            if game:
                values.update(game_status=game.status, game_type=game.type, map_guid=game.guid,
                    game_tick=getattr(core, 'total_tick_time', None),
                    members=[dict(guid=m.player_guid, type=m.type, faction=m.faction,
                        position=m.position, hero=m.select_hero_id)
                        for m in game.AllCombatMembers().itervalues()],
                    hero_pool=list(core.hero_select_system.GetSelectHeroPool()),
                    open_heroes=gdata.GetOpenHeroList(), open_heroes_valid=gdata.CheckOpenHeroListValid())
            if unit:
                values.update(unit_guid=unit.guid, hero_id=getattr(unit, 'hero_id', None),
                    unit_pos=[unit.position.x, unit.position.y, unit.position.z], unit_hp=getattr(unit, 'hp', None),
                    unit_dead=getattr(unit, 'is_dead', None))
            record('sample', **values)
        except Exception as error:
            record('sample_error', error=str(error))
        __builtin__.hall_env.timer_mgr.NewTimer(2000, 0, sample)

    def wrap_function(module, name):
        key = (module, name)
        original = _practice_originals.setdefault(key, getattr(module, name))

        def observed(*args, **kwargs):
            record('original_enter', function=name, args=args, kwargs=kwargs)
            result = original(*args, **kwargs)
            record('original_completed', function=name)
            return result

        setattr(module, name, observed)

    wrap_function(visual_main, 'StartLocalGame')
    wrap_function(visual_main, 'LeaveGameOverUI')
    key = (hall, 'Start')
    original_start = _practice_originals.setdefault(key, hall.Start)

    def start(*args, **kwargs):
        result = original_start(*args, **kwargs)
        __builtin__.hall_env.timer_mgr.NewTimer(2000, 0, sample)
        return result

    hall.Start = start
    klass = notify.NotifyManager
    key = (klass, 'NotifyServer')
    original_notify = _practice_originals.setdefault(key, klass.NotifyServer)
    counts = {}

    def notify_server(self, name, *args):
        counts[name] = counts.get(name, 0) + 1
        if counts[name] <= 3:
            record('notify_server', name=name, sync=self._is_sync, server=self._is_svr, args=args)
        return original_notify(self, name, *args)

    klass.NotifyServer = notify_server
    record('observer_installed', send_salt=RpcIndexer.SEND_RPC_SALT,
        recv_salt=RpcIndexer.RECV_RPC_SALT,
        start_local_game_index=RpcIndexer.calculate_rpc_index('StartLocalGame', RpcIndexer.SEND_RPC_SALT))
