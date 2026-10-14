def _phase5b_observe(gate):
    def state(where):
        print('PHASE5B_STATE %s enforce_encryption=%r encrypted=%r zipped_enable=%r compressor=%r sessionseed=%r status=%r con_type=%r login_step=%r stage=%r account_present=%r player_present=%r reply_callbacks=%r' %
              (where, gate.enforce_encryption, gate.encrypted, gate.zipped_enable,
               gate.compressor, gate.sessionseed, gate.status, gate.con_type,
               __builtin__.genv.login_step, __builtin__.genv.stage_state,
               getattr(__builtin__.genv, 'account', None) is not None,
               getattr(__builtin__.genv, 'player', None) is not None,
               len(gate.get_event_callback_list(gate.CB_ON_CONNECT_REPLY))))

    original_send = gate._connect_server
    original_reply = gate.connect_reply

    def send(auth_msg=''):
        state('before_connect_server')
        result = original_send(auth_msg)
        state('after_connect_server')
        return result

    def reply(typ, entityid, extramsg):
        print('PHASE5B_CONNECT_REPLY type=%r entityid=%r extramsg=%r' % (typ, entityid, extramsg))
        state('before_connect_reply')
        result = original_reply(typ, entityid, extramsg)
        state('after_connect_reply')
        return result

    gate._connect_server = send
    gate.connect_reply = reply
    state('gate_created')
