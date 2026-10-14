_success_player_originals = {}
_success_hooks_installed = False


def _success_observe(gate):
    import json
    import both.consts
    import game_hall.login_stage as stage
    import game_hall.hall_main as hall
    from mbengine.common.EntityFactory import EntityFactory
    from mbengine.common.EntityManager import EntityManager
    klass = EntityFactory.instance().get_entity_class('PlayerAvatar')

    def record(event, entity=None, **extra):
        env = __builtin__.genv
        player = getattr(env, 'player', None)
        values = dict(event=event, entity_id=str(entity.id) if entity else None,
            player_present=player is not None, player_is_entity=entity is not None and player is entity,
            received_seq=env.gate_client.received_seq if env.gate_client else None,
            status=entity.statusGet() if entity else None,
            online=entity.statusIn(both.consts.EPlayerStatus.ONLINE) if entity else False,
            login_step=env.login_step, stage=env.stage_state,
            ui_type=__builtin__.gui.ui_type,
            login_ui_present=__builtin__.gui.login_ui is not None,
            current_ui_class=__builtin__.gui.current_uistage.__class__.__name__ if __builtin__.gui.current_uistage else None,
            registry=[str(eid) for eid in EntityManager._entities],
            auth_uid_present=bool(env.account_info.get('u')))
        values.update(extra)
        print('PHASE5_LOGIN_SUCCESS_JSON ' + json.dumps(values, sort_keys=True))

    original_event = _success_player_originals.setdefault(klass, klass.EventOnPlayerLogin)

    def event_login(self, **kwargs):
        record('event_player_login_enter', self)
        result = original_event(self, **kwargs)
        record('event_player_login_completed', self)
        return result

    klass.EventOnPlayerLogin = event_login
    global _success_hooks_installed
    if not _success_hooks_installed:
        _success_hooks_installed = True
        original_success = stage.OnLoginSucc
        original_hall = hall.Start
        original_goto = __builtin__.gui.GotoUi

        def login_success(*args, **kwargs):
            record('on_login_succ_enter', __builtin__.genv.player)
            result = original_success(*args, **kwargs)
            record('on_login_succ_completed', __builtin__.genv.player)
            return result

        def hall_start(*args, **kwargs):
            record('hall_start_enter', __builtin__.genv.player)
            try:
                result = original_hall(*args, **kwargs)
            except:
                record('hall_start_exception', __builtin__.genv.player)
                raise
            record('hall_start_completed', __builtin__.genv.player)
            return result

        def goto(*args, **kwargs):
            record('ui_transition_enter', __builtin__.genv.player)
            result = original_goto(*args, **kwargs)
            record('ui_transition_completed', __builtin__.genv.player)
            return result

        stage.OnLoginSucc = login_success
        hall.Start = hall_start
        __builtin__.gui.GotoUi = goto
    record('success_observer_installed')
