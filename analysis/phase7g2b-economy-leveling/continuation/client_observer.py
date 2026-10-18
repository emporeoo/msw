print('PHASE7G2B_EPOCH __EPOCH__')


def _phase7g2b_observe():
    import json
    import gcore.bases.notify_manager as notify
    owner = notify.NotifyManager
    current = owner.RecvNotifyMessage
    if getattr(getattr(current, 'im_func', current), '_phase7g2b_installed', False):
        return
    original = current

    def simple(value):
        if hasattr(value, 'guid'):
            return dict(unit_guid=value.guid)
        if isinstance(value, (list, tuple)):
            return [simple(item) for item in value]
        if isinstance(value, dict):
            return dict((str(key), simple(item)) for key, item in value.items())
        if value is None or isinstance(value, (int, long, float, bool, basestring)):
            return value
        return '<unsupported>'

    def receive(self, msg, notify_from=None):
        decoded = gencoder.decode(msg)
        opcode = decoded[-1]
        tracked = opcode in (235, 366, 262, 255, 256, 261, 92)
        if tracked:
            print('PHASE7G2B_RECV_ENTER ' + json.dumps(dict(opcode=opcode)))
        result = original(self, msg, notify_from)
        if tracked:
            try:
                main = visual_env.main_unit
                state = dict(guid=main.guid, level=main.lv, gold=main.gold,
                    total_gold=main.total_gold, exp=main.exp, total_exp=main.total_exp,
                    health=main.health, max_health=main.max_health, mana=main.mana) if main else None
                print('PHASE7G2B_RECV_DONE ' + json.dumps(dict(opcode=opcode,
                    args=simple(decoded), tick=visual_env.total_tick_time,
                    server_tick=visual_env.sync_server_tick_time, main=state), sort_keys=True))
            except Exception:
                print('PHASE7G2B_OBSERVER_ERROR opcode=%s' % opcode)
        return result

    receive._phase7g2b_installed = True
    owner.RecvNotifyMessage = receive
    print('PHASE7G2B_RECEIVER_INSTALLED')
