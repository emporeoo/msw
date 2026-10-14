_hall_originals = {}
_hall_sample = None
_hall_start_original = None


def _hall_observe(gate):
    import json
    import traceback
    import ui.panel_mgr
    from mbengine.common.EntityFactory import EntityFactory
    from mbengine.common.RpcIndex import RpcIndexer
    klass = EntityFactory.instance().get_entity_class('PlayerAvatar')

    def record(event, **extra):
        values = dict(event=event, tick=gtime.Tick())
        values.update(extra)
        print('PHASE6A_JSON ' + json.dumps(values, sort_keys=True))

    dispatch_original = gate.dispatch_rpc

    def dispatch(name, *args):
        if name == 'send_entity_message':
            index = args[2]
            method = next((n for n, i in RpcIndexer.SEND_CACHE.iteritems() if i == index), None)
            record('request', method=method, index=index,
                stack=traceback.format_list(traceback.extract_stack(limit=7)[:-1]))
        return dispatch_original(name, *args)

    gate.dispatch_rpc = dispatch
    for name in ('GetHallActivityCb', 'HallPong', 'UpdateServerTime'):
        method = getattr(klass, name).rpcmethod
        key = (klass, name)
        original = _hall_originals.setdefault(key, method.func)

        def wrap(original, name):
            def callback(self, *args, **kwargs):
                record('callback_enter', method=name, arguments=args)
                result = original(self, *args, **kwargs)
                record('callback_completed', method=name, activities_count=self.update_hall_acts_count,
                    hall_acts=list(self.hall_acts), is_pinging=self.is_pinging)
                return result
            return callback

        method.func = wrap(original, name)
    record('observer_installed', recv_salt=RpcIndexer.RECV_RPC_SALT,
        callbacks={n: RpcIndexer.RPC2INDEX.get(n) for n in ('GetHallActivityCb', 'HallPong', 'UpdateServerTime')})

    def sample():
        try:
            player = __builtin__.genv.player
            current = __builtin__.gui.current_uistage
            loading = __builtin__.gui.common_loading_ui
            scene = ui.panel_mgr.get_panel('hall.hall_scene')
            record('sample', player_present=player is not None,
                player_id=str(player.id) if player else None,
                status=player.statusGet() if player else None,
                login_type=player.login_type if player else None,
                gate_status=gate.status, con_type=gate.con_type,
                current_ui=current.__class__.__name__ if current else None,
                loaded=bool(__builtin__.gui.IsLoaded()),
                loading_visible=bool(loading and loading.is_visible()),
                hall_scene_present=scene is not None,
                hall_scene_visible=bool(scene and scene.is_visible()),
                panels=sorted(ui.panel_mgr.PANEL_DICT),
                enter_hall_status=player.enter_hall_status if player else None,
                entering=bool(player and player.enter_hall_coroutine),
                activities_count=player.update_hall_acts_count if player else None,
                hall_acts=list(player.hall_acts) if player else None,
                is_pinging=player.is_pinging if player else None,
                ping_time=player.ping_time if player else None,
                hall_waiting=player.is_hall_waiting_ui if player else None)
        except Exception as error:
            record('sample_error', error=str(error))
        __builtin__.hall_env.timer_mgr.NewTimer(5000, 0, sample)

    global _hall_sample, _hall_start_original
    _hall_sample = sample
    if _hall_start_original is None:
        import game_hall.hall_main as hall
        _hall_start_original = hall.Start

        def start(*args, **kwargs):
            result = _hall_start_original(*args, **kwargs)
            __builtin__.hall_env.timer_mgr.NewTimer(5000, 0, _hall_sample)
            return result

        hall.Start = start
