# DEVELOPMENT ONLY: scoped SDK continuation without an account identity.
import __builtin__
import sys

print('PHASE5A_DEVELOPMENT_OVERRIDE_20261014_A')
_phase5a_import = __builtin__.__import__
_phase5a_installed = set()
_phase5a_sdk_unblocked = False


def _phase5a_target():
    env = getattr(__builtin__, 'genv', None)
    if env is None:
        return None
    info = env.login_server_dict.get(950104)
    if info is None or 950104 not in env.login_valid_server_list:
        return None
    gates = [gate for rows in info.cluster_gate_dict.values() for gate in rows]
    if gates != [('192.168.1.42', 22104)]:
        raise RuntimeError('PHASE5A unexpected development gate pool')
    return info


def _phase5a_install():
    channel = sys.modules.get('game_hall.channel_util')
    if 'channel' not in _phase5a_installed and channel is not None and hasattr(channel, 'IsSessionExpired'):
        original_login_cb = channel.LoginCb
        original_is_login = channel.IsLogin

        def login_cb(err_code):
            global _phase5a_sdk_unblocked
            native = channel.social.get_channel()
            code = native.get_prop_str('NETEASE_GLOBAL_LOGIN_CODE')
            env = getattr(__builtin__, 'genv', None)
            if (err_code == 10 and code == '1002' and str(native) == 'netease_global'
                    and env is not None and env.stage_state == channel.both.consts.EStageState.LOGIN
                    and _phase5a_target() is not None):
                if native.get_prop_str('UID') or native.get_prop_str('UIN') or native.get_prop_str('SESSION'):
                    raise RuntimeError('PHASE5A expected empty SDK identity')
                _phase5a_sdk_unblocked = True
                print('PHASE5A_SDK_UNBLOCK err=10 code=1002 native_login=%r UID_empty=True UIN_empty=True SESSION_empty=True' % native.is_login)
                channel.game_hall.login_stage.LoginChannelSuccCb()
                channel.TryEnterGame()
                return
            return original_login_cb(err_code)

        def is_login():
            env = getattr(__builtin__, 'genv', None)
            if (_phase5a_sdk_unblocked and _phase5a_target() is not None
                    and env.stage_state == channel.both.consts.EStageState.LOGIN):
                return True
            return original_is_login()

        channel.LoginCb = login_cb
        channel.IsLogin = is_login
        _phase5a_installed.add('channel')
        print('PHASE5A_CHANNEL_HOOK_INSTALLED')

    main = sys.modules.get('game_ui.dialog.login.login_main')
    if 'selection' not in _phase5a_installed and main is not None and hasattr(main, 'Panel'):
        original_region = main.Panel.SetLoginEntryInfoByRegion
        original_enter = main.Panel.DoEnterGame

        def select_region(panel):
            info = _phase5a_target()
            if info is None:
                return original_region(panel)
            panel.SetLoginEntryInfo(info, False)
            panel.ShowLoginEntry()
            print('PHASE5A_ACTIVE_SERVER 950104 Phase5A_DEV 192.168.1.42:22104')

        def enter_game(panel):
            info = _phase5a_target()
            if info is None or not _phase5a_sdk_unblocked:
                raise RuntimeError('PHASE5A refusing entry without dev server and observed SDK failure')
            panel.SetLoginEntryInfo(info, False)
            print('PHASE5A_ENTER_GAME server=950104 account_uid_empty=%r account_token_empty=%r' %
                  (not __builtin__.genv.account_info.get('u'), not __builtin__.genv.account_info.get('t')))
            return original_enter(panel)

        main.Panel.SetLoginEntryInfoByRegion = select_region
        main.Panel.DoEnterGame = enter_game
        _phase5a_installed.add('selection')
        print('PHASE5A_SELECTION_HOOK_INSTALLED')

    stage = sys.modules.get('game_hall.login_stage')
    if 'gate' not in _phase5a_installed and stage is not None and hasattr(stage, '_ConnectFailed'):
        original_connect = stage.ConnectGate

        def connect_gate(host, port):
            info = _phase5a_target()
            selected = __builtin__.genv.login_server_info
            selected_gates = [gate for rows in selected.cluster_gate_dict.values() for gate in rows] if selected else []
            # Discovery refreshes replace row objects while a connection is pending.
            if (info is None or selected is None or selected.server_no != 950104
                    or selected_gates != [('192.168.1.42', 22104)]
                    or (host, port) != ('192.168.1.42', 22104) or not _phase5a_sdk_unblocked):
                raise RuntimeError('PHASE5A refusing unexpected gate')
            print('PHASE5A_CONNECT_GATE server=950104 host=%s port=%s' % (host, port))
            return original_connect(host, port)

        stage.ConnectGate = connect_gate
        _phase5a_installed.add('gate')
        print('PHASE5A_GATE_GUARD_INSTALLED')


def _phase5a_import_hook(name, globals=None, locals=None, fromlist=(), level=-1):
    result = _phase5a_import(name, globals, locals, fromlist, level)
    _phase5a_install()
    if len(_phase5a_installed) == 3:
        __builtin__.__import__ = _phase5a_import
        print('PHASE5A_IMPORT_HOOK_REMOVED')
    return result


__builtin__.__import__ = _phase5a_import_hook
