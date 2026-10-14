"""Publish static investigation candidates and evidence-linked review indexes."""

import json
import re

from build_diff import OUT, RECOVERED, virtual_name, write_json


NEW_REVIEWS = {
    'eqp_yaolan.py': ('Healing/shield event hooks, charge cooldown acceleration, targeted temporary HP and speed buffs.', ['SpellLearn', '_OnShieldOrCure', 'SpellStart'], 'Gameplay equipment support.'),
    'eqp_liangzi.py': ('Recurring shield/CD buffs; hero damage resets the cooldown buff duration.', ['SpellStart', '_OnCDBuffDel', '_OnTakeDamage'], 'Gameplay equipment support.'),
    'eqp_hp_guanghuan.py': ('Area triggers and timers select buffs using current health ratio; death/rebirth manages the trigger.', ['StartTrigger', 'OnTrigger', 'TranslateCurBuff'], 'Gameplay equipment aura support.'),
    'eqp_huoshen.py': ('Spell-cast and attack callbacks apply extra damage, cooldown buffs and periodic area damage.', ['_OnCastSpell', '_OnAtk', '_DamageTimer'], 'Gameplay equipment support.'),
    'eqp_lianzhu.py': ('Attack-effect damage accumulates a trigger ratio, then applies slow and caster healing by attack type.', ['_ATKDamage'], 'Gameplay equipment support.'),
    'eqp_dev_buff.py': ('Monster/boss deaths add a stacking buff, with attacker/faction/distance conditions.', ['_OnKillUnit'], 'Gameplay equipment support; dev in this name does not prove debugging.'),
    'eqp_lengjing.py': ('Selects a low-health ally, applies shields, then redirects a portion of later damage to the caster.', ['SpellStart', '_OnTakeDamage'], 'Gameplay equipment support.'),
    'eqp_xueqing.py': ('Debuff events mark an enemy; allied damage consumes the mark, and an allied kill grants speed/healing.', ['_OnAddDebuff', '_OnTakeDamage', '_OnTargetDead'], 'Gameplay equipment support.'),
    'pilihuo_passive_defend.py': ('Damage and buff hooks manage marked victims and special speed-buff detection.', ['SpellStart', 'OnAddedBuff', 'CheckSpecialSpeedUpBuff'], 'A separate combat ability variant; exact mode assignment is untraced.'),
    'pilihuo_spl1_defend.py': ('Crash projectile hit deals damage to the first target and surrounding targets, then adds buffs.', ['SpellLaunchMissile', '_MissileHitCallBack'], 'A separate combat ability variant; exact mode assignment is untraced.'),
    'pilihuo_spl3_defend.py': ('Tracks achievement casts and sets up movement, position and visual-effect state for a multi-step ability.', ['SpellLearn', 'SpellStart', '_ArriveCb'], 'A separate combat ability variant; exact mode assignment is untraced.'),
    'pilihuo_spl3_1_defend.py': ('Completes a triangle movement sequence, selects triangle targets, damages them and adjusts cooldown.', ['SpellStart', '_ArriveCb'], 'A separate combat ability variant; exact mode assignment is untraced.'),
    'pilihuo_spl4_defend.py': ('Checks marked victims, selects a target, moves toward it and triggers area damage/buffs on animation hit.', ['SpellCheck', 'StartSpellForceMove', '_AnimationHit'], 'A separate combat ability variant; exact mode assignment is untraced.'),
    'xingjue_atk.py': ('Creates a muzzle effect at a model socket after resolving replacement effects.', ['ShowQiangkouSfx'], 'Visual support for the changed attack module.'),
    'pilihuo_spl4.py': ('Visual-side auto-selection sorts by health and prioritizes targets carrying a configured buff.', ['SpellAutoSelect'], 'Visual targeting support for the combat ability.'),
    'tianmu.py': ('Reads cosmetic ownership/buffs, displays effects and frames, and invokes player activation methods.', ['CalcTianmuData', 'ItemBtnClick', 'SetMultiUse'], 'Tianmu cosmetic customization UI, not local account creation.'),
    'prepare_tianmu_head.py': ('Initializes a loading card using the current player and updates the displayed hero/skin.', ['InitFixed', 'set_hero_id'], 'Hero-card UI for cosmetic preview.'),
    'prepare_fake_loading.py': ('Builds ten preview cards using fixed hero/skin choices, renders the selected cosmetic and saves a guide flag.', ['InitUI', 'show_tianmu', '_show_tianmu_guide'], 'A cosmetic loading-screen preview; no battle creation, fake account or matchmaking result.'),
    'tianmu_ctrl.py': ('Collects member cosmetic IDs, creates resources and displays faction effects/frames with a cooldown.', ['IsTianmuActive', 'SetupTianmu', 'ShowTianmu'], 'Cosmetic control during battle loading; excludes replay/watch/reconnect.'),
    'tianmu_ui.py': ('Sends NotifyLaunchTianmu through the existing notification manager and displays show/stop callbacks.', ['LaunchTianmu', 'NotifyShowTianmu', 'NotifyStopTianmu'], 'Cosmetic notification/UI bridge; transport depends on sync mode.'),
    'tianmu_util.py': ('Collects member cosmetic IDs, preloads effects and excludes tutorial/shiwan/tower-defense/autocard modes.', ['GetTianmuDict', 'PrepareTianmu', 'IsNoTianmuMode'], 'Shared cosmetic preparation helper.'),
}

TARGETS = [
    (1, 'game_hall/login_stage.py', ['ConnectGate'], 'Start here: observed gate creation with msgpack and start_game(5, login_gs_name). Trace the first account-creation boundary before choosing any server implementation.', 'What handshake and entity events must occur before AccountAvatar.on_become_player?'),
    (2, 'mbengine/client/AsioUdpGateClient.py', ['start_game', 'channel_cb', '_session_seed_request', 'seed_reply', '_send_session_key', 'session_key_ok', '_connect_server', 'connect_reply', 'create_entity', 'entity_message'], 'Follow the transport called by ConnectGate. Only the creation/dispatch boundary was sampled in Phase 3.', 'Separate native asiocore responsibilities, connection/session establishment and entity dispatch; wire bytes remain unverified.'),
    (3, 'game_hall/login_stage.py', ['RequestHttpData', 'HttpCB_ServerList', 'DoTryConnectServer', '_ConnectFailed', '_ConnectReplyCb'], 'Gate addresses originate from server discovery; online errors and retries remain in this module.', 'Which HTTP data and selected cluster/gate entries are prerequisites for the chosen login attempt?'),
    (4, 'both/data/http_data.py', ['ParseHttpData_ServerList'], 'Parser invoked by HttpCB_ServerList; its full format was deliberately not reconstructed in Phase 3.', 'What is the smallest accepted server-list response and how does it populate gate/GS selection?'),
    (5, 'mb/entities/account_avatar_class.py', ['on_become_player'], 'Confirmed account entity sets genv.account and invokes login().', 'Which server-originated event makes the account entity become the local avatar?'),
    (6, 'mb/components/account_login_logic.py', ['login', 'TryLoginGameResult', 'RefreshLoginEntry', 'AuthLoginCb'], 'Existing TryLoginGame request and error/auth callbacks are absent from the overlay.', 'Which success sequence progresses to PlayerAvatar, and which SDK/session fields are actually required?'),
    (7, 'mbengine/client/ServerProxy.py', ['ServerProxy.call_server_method', 'ServerProxy.call_service_method'], 'Request wrapper used by account/player logic; observed entity messages use RPC indexing and packed parameters.', 'Trace encoding and dispatch without assuming method names equal wire strings.'),
    (8, 'mb/entities/player_avatar_class.py', ['init_from_dict', 'on_become_player', 'CallServerMethod'], 'Server-provided entity dictionary initializes profile components; no substitute PlayerAvatar appears in the overlay.', 'Determine required versus optional fields and the event order needed for login completion.'),
    (9, 'mb/components/player_event_logic.py', ['EventOnPlayerLogin'], 'Sets genv.player, records login success, enters hall and initiates post-login requests.', 'Which immediate post-login requests block the first useful lobby screen?'),
    (10, 'game_hall/hall_main.py', ['Start', 'EnterHall'], 'Confirmed hall UI initialization and player-dependent entry.', 'Find the bounded lobby readiness condition and required player callbacks.'),
    (11, 'mb/components/player_hall_logic.py', ['ActionOnEnterHall', '_ActionOnEnterHall'], 'Hall entry coroutine runs profile/tutorial/status/UI steps.', 'Which steps are mandatory for a minimal login-to-lobby slice?'),
    (12, 'mb/components/player_match_logic.py', ['DoRequestMatch', 'RequestMatchResult', 'ConfirmMatch', 'MatchSuccess', 'StartLocalGame'], 'Online matching requests remain separate from direct login-screen offline entry.', 'After login/lobby, identify the smallest match request/result sequence; do not begin this until the login boundary is resolved.'),
    (13, 'game_hall/connect_combat.py', ['TryConnectServer', 'ConnectGate', '_ConnectSucc', '_ConnectFailed'], 'Overlay adds only a hall-state assignment after connection success.', 'Determine combat destination/auth handoff and whether the new assignment changes readiness.'),
    (14, 'gvisual/visual_main.py', ['StartLocalGame'], 'Control path: existing local initialization with no player; not an overlay module.', 'Use as a comparison boundary for offline versus online behavior, without inventing fake online responses.'),
    (15, 'gcore/bases/notify_manager.py', ['NotifyServer', 'SetSyncMode'], 'Confirmed local dispatch in nonsync mode and combat notification send in sync mode.', 'Keep local notifications separate from actual network sends.'),
]


def main():
    summary = json.loads((OUT / 'diff_summary.json').read_text())
    manifests = {a: json.loads((RECOVERED / (a + '_manifest.json')).read_text()) for a in ('original', 'revival')}
    index = {a: {virtual_name(e): e for e in m['inputs'].values()} for a, m in manifests.items()}

    def evidence(archive, name, functions):
        entry = index[archive][name]
        lines = (RECOVERED / entry['py']).read_text(encoding='utf8').splitlines()
        refs = []
        for function in functions:
            qualifier, _, method = function.rpartition('.')
            owner, hits = None, []
            for i, line in enumerate(lines, 1):
                cl = re.match(r'class (\w+)', line)
                if cl:
                    owner = cl[1]
                if re.match(r'\s*def ' + re.escape(method) + r'\(', line) and (not qualifier or qualifier == owner):
                    hits.append(i)
            if len(hits) != 1:
                raise ValueError('ambiguous/missing evidence function: ' + name + ':' + function)
            refs.append({'function': function, 'line': hits[0]})
        return dict(source_path=str((RECOVERED / entry['py']).resolve()), blob=entry['source_blob'],
                    source_sha256=entry['sha256']['py'], functions=refs)

    targets = []
    for priority, name, functions, reason, question in TARGETS:
        archive = 'revival' if name in index['revival'] else 'original'
        targets.append(dict(priority=priority, virtual_filename=name, archive=archive,
                            overlay_status=next((r['comparison_status'] for r in summary['files'] if r['virtual_filename'] == name), 'not-in-overlay'),
                            evidence=evidence(archive, name, functions), reason=reason, phase4_question=question,
                            confidence='high for named source boundary; wire behavior unverified'))
    write_json('phase4_targets.json', {'recommended_start': targets[0], 'scope': 'Shortlist only. No packet captures, full wire schema, protocol implementation or recovered-code execution in Phase 3.', 'targets': targets})
    reviews = []
    for row in summary['files']:
        if row['comparison_status'] != 'revival-only':
            continue
        description, functions, purpose = NEW_REVIEWS[row['virtual_filename'].split('/')[-1]]
        reviews.append(dict(virtual_filename=row['virtual_filename'], revival_blob=row['revival_blob'],
                            confirmed_source_behavior=description, likely_purpose=purpose,
                            original_absence='No entry has this confirmed virtual filename in the complete original manifest.',
                            evidence=evidence('revival', row['virtual_filename'], functions),
                            confidence='high for module role; author intent and build provenance unverified'))
    assert len(reviews) == len(NEW_REVIEWS) == 21
    write_json('revival_only.json', {'method': 'Every revival-only source was inspected as text. New means absent from this original archive, not proven written by the revival author.', 'files': reviews})

    endpoints = re.compile(r'https?://[^\s\x27\x22,)]+|localhost|127\.0\.0\.1|(?:[0-9]{1,3}\.){3}[0-9]{1,3}')
    terms = re.compile(r'(?i)offline|StartLocalGame|TryLoginGame|CallServerMethod|self\.server\.|enter_hall_status|connection|auth|rpc_method|BLOCK_LOADING|IS_DEBUG|SELECT_STAGE_LOADING')
    hits, code_hits = [], []
    values = {'+': set(), '-': set()}
    for row in summary['files']:
        if not row['diff_path']:
            continue
        for line in (OUT / row['diff_path']).read_text(encoding='utf8').splitlines():
            if line[:1] not in ('+', '-') or line[:3] in ('+++', '---'):
                continue
            found = endpoints.findall(line)
            if found:
                values[line[0]].update(found)
                hits.append(dict(virtual_filename=row['virtual_filename'], side=line[0], literals=found))
            if row['category'] != 'data/configuration' and terms.search(line):
                code_hits.append(dict(virtual_filename=row['virtual_filename'], side=line[0], text=line[1:]))
    write_json('investigation_scan.json', dict(method='Static scan of every added and removed diff line. Literal set differences ignore moved or renumbered constants. Heuristic hits are investigation aids, not proof of behavior.',
                                             endpoint_literal_hits=hits, added_literal_set_difference=sorted(values['+'] - values['-']),
                                             removed_literal_set_difference=sorted(values['-'] - values['+']), code_candidates=code_hits))
    print('Published %d Phase 4 groups and %d revival-only reviews.' % (len(targets), len(reviews)))


if __name__ == '__main__':
    main()
