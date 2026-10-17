def _phase7g1_observe():
    import json
    import gcore.bases.notify_manager as notify
    owner = notify.NotifyManager
    current = owner.RecvNotifyMessage
    if getattr(getattr(current, 'im_func', current), '_phase7g1_installed', False):
        return
    original_receive = current
    original_send = owner.NotifyServer

    def simple(value):
        if hasattr(value, 'guid'):
            return dict(unit_guid=value.guid)
        if isinstance(value, (list, tuple)):
            return [simple(v) for v in value]
        if isinstance(value, dict):
            return dict((str(k), simple(v)) for k, v in value.items())
        if value is None or isinstance(value, (int, long, float, bool, basestring)):
            return value
        return repr(value)

    def send(self, name, *args):
        if name in ('NotifySuggestSurrender', 'NotifyDecideSurrender'):
            print('PHASE7G1_INPUT ' + json.dumps(dict(name=name, args=simple(args),
                tick=visual_env.total_tick_time), sort_keys=True))
        return original_send(self, name, *args)

    def receive(self, msg, notify_from=None):
        decoded = gencoder.decode(msg)
        opcode = decoded[-1]
        if opcode in (236, 237, 230):
            print('PHASE7G1_RECEIVE ' + json.dumps(dict(opcode=opcode, args=simple(decoded),
                tick=visual_env.total_tick_time), sort_keys=True))
        return original_receive(self, msg, notify_from)

    receive._phase7g1_installed = True
    owner.RecvNotifyMessage = receive
    owner.NotifyServer = send
    import game_ui.dialog.battle.setting_02 as settings
    original_surrender = settings.Panel.SurrenderOrExit

    def surrender(self):
        print('PHASE7G1_ORIGINAL_CONTROL ' + json.dumps(dict(enabled=self.surrender_enable,
            tick=visual_env.total_tick_time, enable_time=visual_env.surrender_enable_time,
            cooldown=visual_env.surrender_cd)))
        return original_surrender(self)

    settings.Panel.SurrenderOrExit = surrender
    print('PHASE7G1_OBSERVER_INSTALLED')
