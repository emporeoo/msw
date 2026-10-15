_match_originals = {}


def _match_observe(gate):
    import json
    import hashlib
    import os
    import game_hall.connect_combat as connect_combat
    from mbengine.client.AsioUdpGateClient import AsioUdpGateClient
    import ui.panel_mgr

    def clean(value):
        if value is None or isinstance(value, (bool, int, long, float, basestring)):
            return value
        if isinstance(value, dict):
            return {str(k): clean(v) for k, v in value.iteritems()}
        if isinstance(value, (tuple, list, set)):
            return [clean(v) for v in value]
        return str(value)

    def record(event, **values):
        values.update(event=event, tick=gtime.Tick())
        print('PHASE7A_JSON ' + json.dumps(clean(values), sort_keys=True))

    def client_state(client):
        if client is None:
            return None
        channel = getattr(client, 'client', None)
        return dict(status=client.status, is_combat=client.is_combat, use_kcp=client.use_kcp,
            host=client.host, port=client.port, gs_name=client.connect_gs_name,
            con_type=client.con_type, compressor=client.compressor, encrypted=client.encrypted,
            channel=channel.__class__.__name__ if channel else None)

    def sample():
        try:
            player = genv.player
            group = getattr(player, 'belong_group', None) if player else None
            record('match_sample', status=player.statusGet() if player else None,
                match_id=getattr(player, 'match_id', None), map_guid=getattr(player, 'map_guid', None),
                combat_info=getattr(player, 'combat_info', None),
                group=group.PackGroupBase() if group else None,
                group_members=sorted(group.member_dict) if group else None,
                hall_gate=client_state(genv.gate_client), combat_gate=client_state(genv.combat_client),
                use_kcp_env=os.environ.get('USE_KCP'), try_kcp_env=os.environ.get('TRY_KCP'),
                panels=sorted(ui.panel_mgr.PANEL_DICT))
        except Exception as error:
            record('match_sample_error', error=str(error))
        __builtin__.hall_env.timer_mgr.NewTimer(1000, 0, sample)

    def wrap(owner, name):
        key = (owner, name)
        original = _match_originals.setdefault(key, getattr(owner, name))

        def observed(*args, **kwargs):
            record('match_original_enter', function=name, args=args[1:] if name.startswith('_connect') else args)
            result = original(*args, **kwargs)
            record('match_original_completed', function=name, result=result)
            return result

        setattr(owner, name, observed)

    for name in ('TryConnectServer', 'ConnectGate', '_ConnectSucc', '_ConnectReplyCb', 'HandleConnectFailed'):
        wrap(connect_combat, name)
    key = (AsioUdpGateClient, '_connect_server')
    original_connect_server = _match_originals.setdefault(key, AsioUdpGateClient._connect_server)

    def connect_server(self, auth_msg=''):
        # The combat authmsg is the device udid: log only its length and digest.
        record('gate_connect_server', is_combat=self.is_combat, gs_name=self.connect_gs_name,
            entityid=self.connect_entityid, device_id=self.device_id, use_kcp=self.use_kcp,
            authmsg_length=len(auth_msg or ''), authmsg_sha256=hashlib.sha256(auth_msg or '').hexdigest(),
            zipped_enable=self.zipped_enable, enforce_encryption=self.enforce_encryption)
        return original_connect_server(self, auth_msg)

    AsioUdpGateClient._connect_server = connect_server
    import game_hall.hall_main as hall
    key = (hall, 'Start')
    original_start = _match_originals.setdefault(key, hall.Start)

    def start(*args, **kwargs):
        result = original_start(*args, **kwargs)
        __builtin__.hall_env.timer_mgr.NewTimer(1000, 0, sample)
        return result

    hall.Start = start
    record('match_observer_installed')
