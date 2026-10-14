_login_player_originals = {}
_login_global_hooks = False


def _login_observe(gate):
    import json
    import both.consts
    import both.oversea_consts as regions
    import game_hall.login_stage as stage
    env = __builtin__.genv
    if _phase5a_target() is None or not _phase5a_sdk_unblocked:
        raise RuntimeError('LOGIN_COMPLETION refusing unguarded region selection')
    before = regions.GetDefaultLocationCode()
    if env.account_info.get('u') or env.account_info.get('t'):
        raise RuntimeError('LOGIN_COMPLETION expected absent SDK identity')
    if both.consts.ERegionCode.MAS != 4 or before not in (0, 4):
        raise RuntimeError('LOGIN_COMPLETION unexpected existing region')
    if not before:
        stage.SetDefaultLocation(both.consts.ERegionCode.MAS)
    after = regions.GetLocationCodeByUid()
    if after != 4:
        raise RuntimeError('LOGIN_COMPLETION original region API did not resolve MAS')
    print('LOGIN_COMPLETION_JSON ' + json.dumps(dict(event='region_selected', before=before,
        region=after, default=regions.GetDefaultLocationCode(), sdk_identity_added=False)))
    from mbengine.common.EntityFactory import EntityFactory
    from mbengine.common.EntityManager import EntityManager
    from mbengine.common.RpcIndex import RpcIndexer
    klass = EntityFactory.instance().get_entity_class('PlayerAvatar')
    original_init, original_create, original_become = _login_player_originals.setdefault(
        klass, (klass.init_from_dict, klass.on_entity_creation, klass.on_become_player))

    def snapshot(event, entity=None, **extra):
        active = __builtin__.genv.gate_client
        proxy = getattr(entity, 'server', None)
        values = dict(event=event, entity_id=str(entity.id) if entity else None,
            class_name=entity.__class__.__name__ if entity else None,
            registry=[str(eid) for eid in EntityManager._entities],
            received_seq=active.received_seq if active else None,
            proxy_owner_matches=entity is not None and proxy is not None and proxy.owner is entity,
            proxy_stub_matches=proxy is not None and proxy.stub is active,
            account_present=__builtin__.genv.account is not None,
            player_present=__builtin__.genv.player is not None,
            player_is_entity=entity is not None and __builtin__.genv.player is entity,
            aid=getattr(entity, 'aid', None), region=getattr(entity, 'region', None),
            status=entity.statusGet() if entity else None,
            login_step=__builtin__.genv.login_step, stage=__builtin__.genv.stage_state)
        values.update(extra)
        print('LOGIN_COMPLETION_JSON ' + json.dumps(values, sort_keys=True))

    def init(self, data):
        snapshot('player_init_enter', self, keys=sorted(data))
        result = original_init(self, data)
        snapshot('player_init_completed', self, original_init_completed=True)
        return result

    def create(self):
        result = original_create(self)
        snapshot('player_created', self, original_init_completed=True, original_create_completed=True)
        return result

    def become(self):
        snapshot('player_promotion_enter', self)
        result = original_become(self)
        snapshot('player_promotion_completed', self, original_callback_completed=True)
        return result

    klass.init_from_dict = init
    klass.on_entity_creation = create
    klass.on_become_player = become
    global _login_global_hooks
    if not _login_global_hooks:
        _login_global_hooks = True
        import game_hall.hall_main as hall
        original_hall = hall.Start
        original_success = stage.OnLoginSucc

        def hall_start(*args, **kwargs):
            snapshot('lobby_boundary', __builtin__.genv.player)
            return original_hall(*args, **kwargs)

        def success(*args, **kwargs):
            snapshot('login_success_enter', __builtin__.genv.player)
            result = original_success(*args, **kwargs)
            snapshot('login_success_completed', __builtin__.genv.player)
            return result

        hall.Start = hall_start
        stage.OnLoginSucc = success
    print('LOGIN_COMPLETION_JSON ' + json.dumps(dict(event='player_observer_installed',
        class_index=RpcIndexer.RPC2INDEX.get('PlayerAvatar'), recv_salt=RpcIndexer.RECV_RPC_SALT)))
