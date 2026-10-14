_phase5d_originals = {}
_phase5d_depth = 0
_phase5d_module_hooks = False
_phase5d_active_gate = None


def _phase5d_observe(gate):
    global _phase5d_active_gate
    _phase5d_active_gate = gate
    import binascii
    import json
    import game_hall.channel_util as channel
    import game_hall.login_stage as stage
    import both.oversea_consts as regions
    import switches
    from mbengine.common.EntityFactory import EntityFactory
    from mbengine.common.EntityManager import EntityManager
    from mbengine.common.RpcIndex import RpcIndexer

    klass = EntityFactory.instance().get_entity_class('AccountAvatar')
    originals = _phase5d_originals.setdefault(klass, (klass.on_become_player, klass.login, klass.on_destroy))

    def record(event, **values):
        print('PHASE5D_JSON ' + json.dumps(dict(event=event, run_tag='PHASE5D_20261014_A', **values), sort_keys=True))

    def snapshot(event, entity=None):
        env = __builtin__.genv
        active = _phase5d_active_gate
        proxy = getattr(entity, 'server', None)
        values = dict(status=active.status, con_type=active.con_type, compressor=bool(active.compressor),
            encrypted=bool(active.encrypted), received_seq=active.received_seq,
            entity_id=str(entity.id) if entity else None, class_name=entity.__class__.__name__ if entity else None,
            registry=[str(eid) for eid in EntityManager._entities],
            account_present=getattr(env, 'account', None) is not None,
            account_is_entity=entity is not None and getattr(env, 'account', None) is entity,
            player_present=getattr(env, 'player', None) is not None,
            proxy_owner_matches=proxy is not None and proxy.owner is entity,
            proxy_stub_matches=proxy is not None and proxy.stub is active,
            login_step=env.login_step, stage=env.stage_state,
            hall_net_status=getattr(entity, 'hall_net_status', None),
            is_doing_login=getattr(entity, 'is_doing_login', None),
            become_player_index=RpcIndexer.RPC2INDEX.get('become_player'), recv_salt=RpcIndexer.RECV_RPC_SALT)
        record(event, **values)

    original_become, original_login, original_destroy = originals

    def become(self):
        snapshot('before_on_become_player', self)
        result = original_become(self)
        snapshot('after_on_become_player', self)
        record('original_callback_completed', entity_id=str(self.id))
        return result

    def login(self):
        global _phase5d_depth
        env = __builtin__.genv
        native = channel.social.get_channel()
        snapshot('login_enter', self)
        record('login_inputs', oversea=bool(switches.OVERSEA),
            sdk_uid_empty=not native.get_prop_str('UID'), sdk_uin_empty=not native.get_prop_str('UIN'),
            sdk_session_empty=not native.get_prop_str('SESSION'), native_login=bool(native.is_login),
            auth_uid_empty=not env.account_info.get('u'), auth_token_empty=not env.account_info.get('t'),
            auth_keys=sorted(env.account_info), account_login_region=env.account_login_region,
            account_region_dict_size=len(env.account_region_dict), login_entry=env.login_entry,
            login_is_new=env.login_is_new, new_login_entry=env.new_login_entry,
            login_gs_name=env.login_gs_name, server_no=env.login_server_info.server_no,
            client_version=env.client_version, hotfix_version=env.hotfix_version,
            is_audit=env.is_audit, intranet_login=getattr(env, 'intranet_login', False))
        _phase5d_depth += 1
        try:
            return original_login(self)
        finally:
            _phase5d_depth -= 1
            safe = dict(env.account_info)
            for key in ('u', 't'):
                if key in safe:
                    safe[key] = '<empty>' if not safe[key] else '<present>'
            record('login_auth_after', auth=safe)
            snapshot('login_exit', self)

    def destroy(self):
        snapshot('before_account_destroy', self)
        return original_destroy(self)

    klass.on_become_player = become
    klass.login = login
    klass.on_destroy = destroy
    original_create = gate.create_entity
    original_entity = gate.entity_message
    original_dispatch = gate.dispatch_rpc

    def create(raw, index, eid, info):
        result = original_create(raw, index, eid, info)
        from mbengine.common.IdManager import IdManager
        entity = EntityManager.getentity(IdManager.bytes2id(eid))
        snapshot('account_created', entity)
        return result

    def message(reliable, eid, raw, index, parameters):
        record('entity_dispatch', reliable=reliable, entity_id_hex=binascii.hexlify(eid),
            raw_hex=binascii.hexlify(raw), index=index, parameters_hex=binascii.hexlify(parameters))
        try:
            return original_entity(reliable, eid, raw, index, parameters)
        finally:
            snapshot('entity_dispatch_completed')

    def dispatch(name, *args):
        if name == 'send_entity_message':
            eid, raw, index, parameters, reliable = args
            record('outgoing_entity_rpc', entity_id_hex=binascii.hexlify(eid), raw_hex=binascii.hexlify(raw),
                index=index, parameters_hex=binascii.hexlify(parameters), reliable=reliable)
        return original_dispatch(name, *args)

    gate.create_entity = create
    gate.entity_message = message
    gate.dispatch_rpc = dispatch

    global _phase5d_module_hooks
    if not _phase5d_module_hooks:
        _phase5d_module_hooks = True
        original_sauth = channel.GetSauthJson
        original_region = regions.GetLocationCodeByUid
        original_goto = stage.GotoLoginStage

        def sauth():
            result = original_sauth()
            if _phase5d_depth:
                record('sauth_read', empty=not result, length=len(result))
            return result

        def region():
            result = original_region()
            if _phase5d_depth:
                record('region_read', region=result)
            return result

        def goto(*args, **kwargs):
            if _phase5d_depth:
                snapshot('goto_login_stage_enter', getattr(__builtin__.genv, 'account', None))
            result = original_goto(*args, **kwargs)
            if _phase5d_depth:
                snapshot('goto_login_stage_exit')
            return result

        channel.GetSauthJson = sauth
        regions.GetLocationCodeByUid = region
        stage.GotoLoginStage = goto
    record('observer_installed', become_player_index=RpcIndexer.RPC2INDEX.get('become_player'),
        try_login_game_index=RpcIndexer.send_rpc_index('TryLoginGame'), recv_salt=RpcIndexer.RECV_RPC_SALT)
